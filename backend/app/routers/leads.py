import csv
from datetime import datetime, timezone
import io
import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from google import genai
from pydantic import BaseModel, Field

from app.core.auth import StaffUser, get_current_staff, require_roles
from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin
from app.schemas.crm import LeadCreate, LeadResponse, LeadStatus, LeadTemperature, LeadUpdate

router = APIRouter(prefix="/api/v1/leads", tags=["leads"])


class LeadNoteCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)


@router.get("/export/csv")
def export_leads_csv(
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> StreamingResponse:
    """Export CRM leads to a downloadable CSV file."""
    if settings.is_demo_active:
        rows = sorted(demo_store.leads, key=lambda r: r["created_at"], reverse=True)
    else:
        supabase = get_supabase_admin()
        rows = (
            supabase.table("leads")
            .select("*")
            .order("created_at", desc=True)
            .execute()
            .data
        )

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "id",
            "service_type",
            "budget_inr",
            "budget_text",
            "timeline",
            "lead_score",
            "temperature",
            "status",
            "workflow_stage",
            "created_at",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                r.get("id"),
                r.get("service_type"),
                r.get("budget_inr"),
                r.get("budget_text"),
                r.get("timeline"),
                r.get("lead_score"),
                r.get("temperature"),
                r.get("status"),
                r.get("workflow_stage", "lead_created"),
                r.get("created_at"),
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=devlead-leads.csv"},
    )


@router.get("", response_model=list[LeadResponse])
def list_leads(
    temperature: LeadTemperature | None = Query(default=None),
    lead_status: LeadStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> list[LeadResponse]:
    if settings.is_demo_active:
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
    if settings.is_demo_active:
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
    if settings.is_demo_active:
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
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    if settings.is_demo_active:
        return [
            a
            for a in sorted(demo_store.activities, key=lambda x: x["created_at"], reverse=True)
            if a["lead_id"] == lead_id
        ]

    supabase = get_supabase_admin()
    return (
        supabase.table("activities")
        .select("*")
        .eq("lead_id", lead_id)
        .order("created_at", desc=True)
        .execute()
        .data
    )


@router.get("/{lead_id}/notes")
def list_lead_notes(
    lead_id: str,
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    if settings.is_demo_active:
        return [
            n
            for n in sorted(demo_store.lead_notes, key=lambda x: x["created_at"], reverse=True)
            if n["lead_id"] == lead_id
        ]
    supabase = get_supabase_admin()
    return (
        supabase.table("lead_notes")
        .select("*")
        .eq("lead_id", lead_id)
        .order("created_at", desc=True)
        .execute()
        .data
    )


@router.post("/{lead_id}/notes", status_code=status.HTTP_201_CREATED)
def add_lead_note(
    lead_id: str,
    payload: LeadNoteCreate,
    staff: StaffUser = Depends(require_roles("admin", "sales")),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    if settings.is_demo_active:
        note = {
            "id": str(uuid.uuid4()),
            "lead_id": lead_id,
            "staff_id": staff.id,
            "author_name": staff.full_name,
            "content": payload.content.strip(),
            "created_at": now,
        }
        demo_store.lead_notes.append(note)
        demo_store.activities.append(
            {
                "id": str(uuid.uuid4()),
                "lead_id": lead_id,
                "customer_id": None,
                "actor_type": "staff",
                "actor_id": staff.id,
                "action": "note_added",
                "details_json": {"author": staff.full_name},
                "created_at": now,
            }
        )
        return note

    supabase = get_supabase_admin()
    note = (
        supabase.table("lead_notes")
        .insert(
            {
                "lead_id": lead_id,
                "staff_id": staff.id,
                "author_name": staff.full_name,
                "content": payload.content.strip(),
            }
        )
        .execute()
        .data[0]
    )
    supabase.table("activities").insert(
        {
            "lead_id": lead_id,
            "actor_type": "staff",
            "actor_id": staff.id,
            "action": "note_added",
            "details_json": {"author": staff.full_name},
        }
    ).execute()
    return note


@router.post("/{lead_id}/proposal")
def generate_lead_proposal(
    lead_id: str,
    staff: StaffUser = Depends(require_roles("admin", "sales")),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Generate a structured project proposal draft and advance workflow_stage to proposal_generated."""
    lead_obj = get_lead(lead_id, staff, settings)
    service_label = lead_obj.service_type.replace("_", " ").title()
    proposal = (
        f"# Project Proposal: {service_label}\n\n"
        f"**Estimated Budget**: {lead_obj.budget_text or 'To be finalized after discovery'}\n"
        f"**Target Timeline**: {lead_obj.timeline or '4–8 weeks'}\n\n"
        f"## Scope & Deliverables\n"
        f"- Architecture & UI/UX design\n"
        f"- Core {service_label} development & API integration\n"
        f"- QA testing, deployment, and handover\n\n"
        f"Prepared by {staff.full_name} · DevLead Studio"
    )

    if settings.has_gemini:
        try:
            client = genai.Client(api_key=settings.gemini_api_key)
            resp = client.models.generate_content(
                model=settings.gemini_model,
                contents=(
                    f"Write a concise markdown software project proposal (max 200 words) for:\n"
                    f"Service: {service_label}\nBudget: {lead_obj.budget_text}\n"
                    f"Timeline: {lead_obj.timeline}\nRequirements: {lead_obj.requirements_json}"
                ),
            )
            if resp.text:
                proposal = resp.text.strip()
        except Exception:
            pass

    update_lead(
        lead_id,
        LeadUpdate(status="proposal_sent", workflow_stage="proposal_generated"),
        staff,
        settings,
    )
    return {"lead_id": lead_id, "workflow_stage": "proposal_generated", "proposal_markdown": proposal}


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

    if updates.get("status") == "won" and "workflow_stage" not in updates:
        updates["workflow_stage"] = "deal_won"
    elif updates.get("status") == "lost" and "workflow_stage" not in updates:
        updates["workflow_stage"] = "deal_lost"

    if settings.is_demo_active:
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
