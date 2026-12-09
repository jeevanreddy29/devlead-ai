from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import StaffUser, get_current_staff, require_roles
from app.core.config import get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin
from app.schemas.crm import CustomerCreate, CustomerResponse, CustomerUpdate

router = APIRouter(prefix="/api/v1/customers", tags=["customers"])


@router.get("", response_model=list[CustomerResponse])
def list_customers(
    limit: int = 50,
    offset: int = 0,
    _: StaffUser = Depends(get_current_staff),
) -> list[CustomerResponse]:
    settings = get_settings()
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
) -> CustomerResponse:
    settings = get_settings()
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
) -> CustomerResponse:
    settings = get_settings()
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
) -> CustomerResponse:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return get_customer(customer_id)

    settings = get_settings()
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
