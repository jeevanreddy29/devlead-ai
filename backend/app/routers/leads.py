from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.auth import StaffUser, get_current_staff, require_roles
from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin
from app.schemas.crm import LeadCreate, LeadResponse, LeadStatus, LeadTemperature, LeadUpdate

router = APIRouter(prefix="/api/v1/leads", tags=["leads"])


@router.get("", response_model=list[LeadResponse])
def list_leads(
    temperature: LeadTemperature | None = Query(default=None),
    lead_status: LeadStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> list[LeadResponse]:
    if settings.demo_mode and not settings.has_supabase:
        rows = demo_store.leads
        if temperature:
            rows = [r for r in rows if r["temperature"] == temperature]
        if lead_status:
            rows = [r for r in rows if r["status"] == lead_status]
        rows = sorted(rows, key=lambda r: r["created_at"], reverse=True)
        return [LeadResponse(**row) for row in rows[offset : offset + limit]]

    supabase = get_supabase_admin()
    query = supabase.table("leads").select("*").order("created_at", desc=True)
    if temperature:
        query = query.eq("temperature", temperature)
    if lead_status:
        query = query.eq("status", lead_status)
    res = query.range(offset, offset + limit - 1).execute()
    return [LeadResponse(**row) for row in res.data]


@router.post("", response_model=LeadResponse, status_code=status.HTTP_201_CREATED)
def create_lead(
    payload: LeadCreate,
    staff: StaffUser = Depends(require_roles("admin", "sales")),
    settings: Settings = Depends(get_settings),
) -> LeadResponse:
    if settings.demo_mode and not settings.has_supabase:
        now = datetime.now(timezone.utc).isoformat()
        lead = {
            "id": str(uuid.uuid4()),
            **payload.model_dump(),
            "assigned_staff_id": None,
            "created_at": now,
            "updated_at": now,
        }
        demo_store.leads.append(lead)
        demo_store.activities.append(
            {
                "id": str(uuid.uuid4()),
                "lead_id": lead["id"],
                "customer_id": lead.get("customer_id"),
                "actor_type": "staff",
                "actor_id": staff.id,
                "action": "lead_created",
                "details_json": {"service_type": lead["service_type"]},
                "created_at": now,
            }
        )
        return LeadResponse(**lead)

    supabase = get_supabase_admin()
    res = supabase.table("leads").insert(payload.model_dump(exclude_none=True)).execute()
    lead = res.data[0]
    supabase.table("activities").insert(
        {
            "lead_id": lead["id"],
            "customer_id": lead.get("customer_id"),
            "actor_type": "staff",
            "actor_id": staff.id,
            "action": "lead_created",
            "details_json": {"service_type": lead["service_type"]},
        }
    ).execute()
    return LeadResponse(**lead)


@router.get("/{lead_id}", response_model=LeadResponse)
def get_lead(
    lead_id: str,
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> LeadResponse:
    if settings.demo_mode and not settings.has_supabase:
        for row in demo_store.leads:
            if row["id"] == lead_id:
                return LeadResponse(**row)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")

    supabase = get_supabase_admin()
    res = supabase.table("leads").select("*").eq("id", lead_id).limit(1).execute()
    if not res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")
    return LeadResponse(**res.data[0])


@router.get("/{lead_id}/activities")
def get_lead_activities(
    lead_id: str,
    _: StaffUser = Depends(get_current_staff),
) -> list[dict]:
    settings = get_settings()
    if settings.demo_mode and not settings.has_supabase:
        return [
            a
            for a in sorted(demo_store.activities, key=lambda x: x["created_at"], reverse=True)
            if a["lead_id"] == lead_id
        ]

    supabase = get_supabase_admin()
    res = (
        supabase.table("activities")
        .select("*")
        .eq("lead_id", lead_id)
        .order("created_at", desc=True)
        .execute()
    )
    return res.data


@router.patch("/{lead_id}", response_model=LeadResponse)
def update_lead(
    lead_id: str,
    payload: LeadUpdate,
    staff: StaffUser = Depends(require_roles("admin", "sales")),
    settings: Settings = Depends(get_settings),
) -> LeadResponse:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return get_lead(lead_id, staff, settings)

    if settings.demo_mode and not settings.has_supabase:
        for lead in demo_store.leads:
            if lead["id"] == lead_id:
                lead.update(updates)
                lead["updated_at"] = datetime.now(timezone.utc).isoformat()
                demo_store.activities.append(
                    {
                        "id": str(uuid.uuid4()),
                        "lead_id": lead["id"],
                        "customer_id": lead.get("customer_id"),
                        "actor_type": "staff",
                        "actor_id": staff.id,
                        "action": "lead_updated",
                        "details_json": {"updated_fields": list(updates.keys())},
                        "created_at": datetime.now(timezone.utc).isoformat(),
                    }
                )
                return LeadResponse(**lead)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")

    supabase = get_supabase_admin()
    res = supabase.table("leads").update(updates).eq("id", lead_id).execute()
    if not res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")
    lead = res.data[0]
    supabase.table("activities").insert(
        {
            "lead_id": lead["id"],
            "customer_id": lead.get("customer_id"),
            "actor_type": "staff",
            "actor_id": staff.id,
            "action": "lead_updated",
            "details_json": {"updated_fields": list(updates.keys())},
        }
    ).execute()
    return LeadResponse(**lead)
