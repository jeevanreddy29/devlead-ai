from datetime import datetime, timezone
import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.core.auth import CustomerUser, StaffUser, get_current_customer, get_current_staff, require_roles
from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin
from app.schemas.crm import CustomerCreate, CustomerResponse, CustomerUpdate

router = APIRouter(prefix="/api/v1/customers", tags=["customers"])


class LinkVisitorRequest(BaseModel):
    visitor_token: str


@router.get("/me")
def get_my_customer_portal(
    customer: CustomerUser = Depends(get_current_customer),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Return the authenticated customer's own profile, leads, conversations, and appointments."""
    if settings.demo_mode and not settings.has_supabase:
        profile = next((c for c in demo_store.customers if c["id"] == customer.customer_id), None)
        leads = [l for l in demo_store.leads if l.get("customer_id") == customer.customer_id]
        convs = [c for c in demo_store.conversations if c.get("customer_id") == customer.customer_id]
        appts = [a for a in demo_store.appointments if a.get("customer_id") == customer.customer_id]
        return {
            "profile": profile,
            "leads": leads,
            "conversations": convs,
            "appointments": appts,
        }

    supabase = get_supabase_admin()
    profile = (
        supabase.table("customers")
        .select("*")
        .eq("id", customer.customer_id)
        .limit(1)
        .execute()
        .data[0]
    )
    leads = (
        supabase.table("leads")
        .select("*")
        .eq("customer_id", customer.customer_id)
        .order("created_at", desc=True)
        .execute()
        .data
    )
    convs = (
        supabase.table("conversations")
        .select("*")
        .eq("customer_id", customer.customer_id)
        .order("updated_at", desc=True)
        .execute()
        .data
    )
    appts = (
        supabase.table("appointments")
        .select("*")
        .eq("customer_id", customer.customer_id)
        .order("scheduled_at", desc=False)
        .execute()
        .data
    )
    return {
        "profile": profile,
        "leads": leads,
        "conversations": convs,
        "appointments": appts,
    }


@router.post("/me/link-visitor")
def link_visitor_to_customer(
    payload: LinkVisitorRequest,
    customer: CustomerUser = Depends(get_current_customer),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Link an anonymous browser visitor_token's enquiries to the authenticated customer."""
    if settings.demo_mode and not settings.has_supabase:
        visitor = next(
            (v for v in demo_store.visitors if v["visitor_token"] == payload.visitor_token),
            None,
        )
        if not visitor:
            return {"linked": False, "updated_leads": 0}
        visitor["linked_customer_id"] = customer.customer_id
        count = 0
        for lead in demo_store.leads:
            if lead.get("visitor_id") == visitor["id"] and not lead.get("customer_id"):
                lead["customer_id"] = customer.customer_id
                count += 1
        for conv in demo_store.conversations:
            if conv.get("visitor_id") == visitor["id"] and not conv.get("customer_id"):
                conv["customer_id"] = customer.customer_id
        return {"linked": True, "updated_leads": count}

    supabase = get_supabase_admin()
    vis_res = (
        supabase.table("visitors")
        .select("*")
        .eq("visitor_token", payload.visitor_token)
        .limit(1)
        .execute()
    )
    if not vis_res.data:
        return {"linked": False, "updated_leads": 0}
    visitor = vis_res.data[0]
    supabase.table("visitors").update({"linked_customer_id": customer.customer_id}).eq(
        "id", visitor["id"]
    ).execute()
    supabase.table("leads").update({"customer_id": customer.customer_id}).eq(
        "visitor_id", visitor["id"]
    ).is_("customer_id", "null").execute()
    supabase.table("conversations").update({"customer_id": customer.customer_id}).eq(
        "visitor_id", visitor["id"]
    ).is_("customer_id", "null").execute()
    return {"linked": True}


@router.get("", response_model=list[CustomerResponse])
def list_customers(
    limit: int = 50,
    offset: int = 0,
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> list[CustomerResponse]:
    if settings.demo_mode and not settings.has_supabase:
        rows = sorted(demo_store.customers, key=lambda c: c["created_at"], reverse=True)
        return [CustomerResponse(**row) for row in rows[offset : offset + limit]]

    supabase = get_supabase_admin()
    res = (
        supabase.table("customers")
        .select("*")
        .order("created_at", desc=True)
        .range(offset, offset + limit - 1)
        .execute()
    )
    return [CustomerResponse(**row) for row in res.data]


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    _: StaffUser = Depends(require_roles("admin", "sales")),
    settings: Settings = Depends(get_settings),
) -> CustomerResponse:
    if settings.demo_mode and not settings.has_supabase:
        now = datetime.now(timezone.utc).isoformat()
        row = {
            "id": str(uuid.uuid4()),
            **payload.model_dump(),
            "created_at": now,
            "updated_at": now,
        }
        demo_store.customers.append(row)
        return CustomerResponse(**row)

    supabase = get_supabase_admin()
    res = supabase.table("customers").insert(payload.model_dump(exclude_none=True)).execute()
    return CustomerResponse(**res.data[0])


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: str,
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> CustomerResponse:
    if settings.demo_mode and not settings.has_supabase:
        for c in demo_store.customers:
            if c["id"] == customer_id:
                return CustomerResponse(**c)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")

    supabase = get_supabase_admin()
    res = supabase.table("customers").select("*").eq("id", customer_id).limit(1).execute()
    if not res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")
    return CustomerResponse(**res.data[0])


@router.patch("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: str,
    payload: CustomerUpdate,
    _: StaffUser = Depends(require_roles("admin", "sales")),
    settings: Settings = Depends(get_settings),
) -> CustomerResponse:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return get_customer(customer_id)

    if settings.demo_mode and not settings.has_supabase:
        for c in demo_store.customers:
            if c["id"] == customer_id:
                c.update(updates)
                c["updated_at"] = datetime.now(timezone.utc).isoformat()
                return CustomerResponse(**c)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")

    supabase = get_supabase_admin()
    res = supabase.table("customers").update(updates).eq("id", customer_id).execute()
    if not res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found.")
    return CustomerResponse(**res.data[0])
