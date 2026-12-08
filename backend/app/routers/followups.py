from datetime import datetime, timezone
import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from google import genai
from pydantic import BaseModel

from app.core.auth import StaffUser, get_current_staff
from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin

router = APIRouter(prefix="/api/v1/followups", tags=["followups"])


class DraftFollowUpRequest(BaseModel):
    lead_id: str
    channel: str = "email"


@router.get("")
def list_followups(
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    if settings.demo_mode and not settings.has_supabase:
        return sorted(demo_store.follow_ups, key=lambda f: f["created_at"], reverse=True)
    supabase = get_supabase_admin()
    return (
        supabase.table("follow_ups")
        .select("*")
        .order("created_at", desc=True)
        .execute()
        .data
    )


@router.post("/draft", status_code=status.HTTP_201_CREATED)
def draft_followup(
    payload: DraftFollowUpRequest,
    staff: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Generate a personalized follow-up draft for a lead using Gemini (with fallback)."""
    now = datetime.now(timezone.utc).isoformat()

    lead: dict[str, Any] | None = None
    if settings.demo_mode and not settings.has_supabase:
        lead = next((l for l in demo_store.leads if l["id"] == payload.lead_id), None)
    else:
        supabase = get_supabase_admin()
        res = supabase.table("leads").select("*").eq("id", payload.lead_id).limit(1).execute()
        lead = res.data[0] if res.data else None

    if not lead:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lead not found.")

    service_label = lead.get("service_type", "software").replace("_", " ").title()
    subject = f"Next steps for your {service_label} project"
    body = (
        f"Hi there,\n\n"
        f"Thank you for speaking with DevLead AI about your {service_label} project. "
        f"We'd love to share a tailored architecture & timeline estimate and answer any questions.\n\n"
        f"Would you be open to a quick 20-minute call this week?\n\n"
        f"Best regards,\n{staff.full_name}\nDevLead Studio"
    )

    if settings.has_gemini:
        try:
            client = genai.Client(api_key=settings.gemini_api_key)
            prompt = (
                f"Write a concise, friendly 3-sentence sales follow-up email for a software company prospect.\n"
                f"Service: {service_label}\n"
                f"Budget: {lead.get('budget_text') or 'Not specified'}\n"
                f"Timeline: {lead.get('timeline') or 'Not specified'}\n"
                f"Score Reason: {lead.get('score_reason') or ''}\n"
                f"Sign off as {staff.full_name}, DevLead Studio."
            )
            resp = client.models.generate_content(model=settings.gemini_model, contents=prompt)
            if resp.text:
                body = resp.text.strip()
        except Exception:
            pass

    if settings.demo_mode and not settings.has_supabase:
        draft = {
            "id": str(uuid.uuid4()),
            "lead_id": payload.lead_id,
            "customer_id": lead.get("customer_id"),
            "channel": payload.channel,
            "subject": subject,
            "message_body": body,
            "status": "draft",
            "scheduled_for": None,
            "sent_at": None,
            "created_by": staff.id,
            "created_at": now,
            "updated_at": now,
        }
        demo_store.follow_ups.append(draft)
        return draft

    supabase = get_supabase_admin()
    return (
        supabase.table("follow_ups")
        .insert(
            {
                "lead_id": payload.lead_id,
                "customer_id": lead.get("customer_id"),
                "channel": payload.channel,
                "subject": subject,
                "message_body": body,
                "status": "draft",
                "created_by": staff.id,
            }
        )
        .execute()
        .data[0]
    )


@router.post("/{followup_id}/send")
def send_followup(
    followup_id: str,
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    if settings.demo_mode and not settings.has_supabase:
        for f in demo_store.follow_ups:
            if f["id"] == followup_id:
                f["status"] = "sent"
                f["sent_at"] = now
                f["updated_at"] = now
                return f
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found.")

    supabase = get_supabase_admin()
    res = (
        supabase.table("follow_ups")
        .update({"status": "sent", "sent_at": now})
        .eq("id", followup_id)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found.")
    return res.data[0]
