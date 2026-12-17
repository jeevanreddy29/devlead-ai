from datetime import datetime, timezone
import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from google import genai
import httpx
from pydantic import BaseModel

from app.core.auth import StaffUser, get_current_staff, require_roles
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
    staff: StaffUser = Depends(require_roles("admin", "sales")),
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
        lead["workflow_stage"] = "followup_drafted"
        return draft

    supabase = get_supabase_admin()
    created = (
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
    supabase.table("leads").update({"workflow_stage": "followup_drafted"}).eq(
        "id", payload.lead_id
    ).execute()
    return created


def _send_via_resend(
    api_key: str,
    from_addr: str,
    to_email: str,
    subject: str,
    body: str,
) -> None:
    resp = httpx.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "from": from_addr,
            "to": [to_email],
            "subject": subject,
            "text": body,
        },
        timeout=15.0,
    )
    if resp.status_code >= 400:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Email delivery failed ({resp.status_code}): {resp.text}",
        )


@router.post("/{followup_id}/send")
def send_followup(
    followup_id: str,
    staff: StaffUser = Depends(require_roles("admin", "sales")),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    delivery_mode = "dry_run"

    if settings.demo_mode and not settings.has_supabase:
        followup = next((f for f in demo_store.follow_ups if f["id"] == followup_id), None)
        if not followup:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found.")
        if settings.resend_api_key:
            cust = next(
                (c for c in demo_store.customers if c["id"] == followup.get("customer_id")),
                None,
            )
            if not cust or not cust.get("email"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Customer has no email address for delivery.",
                )
            _send_via_resend(
                settings.resend_api_key,
                settings.email_from,
                cust["email"],
                followup.get("subject") or "Follow-up from DevLead AI",
                followup["message_body"],
            )
            delivery_mode = "resend"
            followup["status"] = "sent"
            followup["sent_at"] = now
        else:
            followup["status"] = "dry_run"
            followup["sent_at"] = None

        followup["updated_at"] = now
        for l in demo_store.leads:
            if l["id"] == followup["lead_id"]:
                l["workflow_stage"] = "followup_approved"
        demo_store.activities.append(
            {
                "id": str(uuid.uuid4()),
                "lead_id": followup["lead_id"],
                "customer_id": followup.get("customer_id"),
                "actor_type": "staff",
                "actor_id": staff.id,
                "action": "followup_processed",
                "details_json": {"delivery_mode": delivery_mode, "status": followup["status"]},
                "created_at": now,
            }
        )
        return {**followup, "delivery_mode": delivery_mode}

    supabase = get_supabase_admin()
    f_res = supabase.table("follow_ups").select("*").eq("id", followup_id).limit(1).execute()
    if not f_res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Follow-up not found.")
    followup = f_res.data[0]

    if settings.resend_api_key:
        cust_email = None
        if followup.get("customer_id"):
            c_res = (
                supabase.table("customers")
                .select("email")
                .eq("id", followup["customer_id"])
                .limit(1)
                .execute()
            )
            cust_email = c_res.data[0].get("email") if c_res.data else None
        if not cust_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Customer has no email address for delivery.",
            )
        try:
            _send_via_resend(
                settings.resend_api_key,
                settings.email_from,
                cust_email,
                followup.get("subject") or "Follow-up from DevLead AI",
                followup["message_body"],
            )
        except HTTPException:
            supabase.table("follow_ups").update({"status": "failed"}).eq("id", followup_id).execute()
            raise
        delivery_mode = "resend"
        update_payload = {"status": "sent", "sent_at": now}
    else:
        update_payload = {"status": "dry_run", "sent_at": None}

    res = (
        supabase.table("follow_ups")
        .update(update_payload)
        .eq("id", followup_id)
        .execute()
    )
    return {**res.data[0], "delivery_mode": delivery_mode}
