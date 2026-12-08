from datetime import datetime, timezone
import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from app.ai.agent import generate_sales_reply
from app.ai.extractor import extract_requirements
from app.ai.qualifier import qualify_lead
from app.core.auth import StaffUser, get_current_staff
from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin
from app.schemas.ai import ExtractedRequirements, QualificationResult

router = APIRouter(tags=["chat"])


class ChatMessageRequest(BaseModel):
    visitor_token: str
    message: str
    conversation_id: str | None = None
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    consent_given: bool = True


class ChatMessageResponse(BaseModel):
    conversation_id: str
    lead_id: str
    reply: str
    extracted: ExtractedRequirements
    qualification: QualificationResult
    offer_booking: bool


class StaffReplyRequest(BaseModel):
    message: str


@router.post("/api/v1/chat/message", response_model=ChatMessageResponse)
def send_chat_message(
    payload: ChatMessageRequest,
    settings: Settings = Depends(get_settings),
) -> ChatMessageResponse:
    """Process a visitor chat message: persist, extract requirements, qualify lead, and reply."""
    now = datetime.now(timezone.utc).isoformat()

    if settings.demo_mode and not settings.has_supabase:
        # 1. Resolve or create visitor
        visitor = next(
            (v for v in demo_store.visitors if v["visitor_token"] == payload.visitor_token),
            None,
        )
        if not visitor:
            visitor = {
                "id": str(uuid.uuid4()),
                "visitor_token": payload.visitor_token,
                "linked_customer_id": None,
                "consent_given": payload.consent_given,
                "user_agent": None,
                "first_seen_at": now,
                "last_seen_at": now,
            }
            demo_store.visitors.append(visitor)
        else:
            visitor["last_seen_at"] = now

        # 2. Resolve or create conversation
        conv = None
        if payload.conversation_id:
            conv = next(
                (c for c in demo_store.conversations if c["id"] == payload.conversation_id),
                None,
            )
        if not conv:
            conv = next(
                (
                    c
                    for c in demo_store.conversations
                    if c["visitor_id"] == visitor["id"] and c["status"] == "active"
                ),
                None,
            )

        if not conv:
            lead_id = str(uuid.uuid4())
            lead = {
                "id": lead_id,
                "customer_id": visitor.get("linked_customer_id"),
                "visitor_id": visitor["id"],
                "service_type": "unknown",
                "budget_inr": None,
                "budget_text": None,
                "timeline": None,
                "requirements_json": {},
                "lead_score": 0,
                "temperature": "cold",
                "score_reason": None,
                "status": "new",
                "assigned_staff_id": None,
                "created_at": now,
                "updated_at": now,
            }
            demo_store.leads.append(lead)
            conv = {
                "id": str(uuid.uuid4()),
                "visitor_id": visitor["id"],
                "customer_id": visitor.get("linked_customer_id"),
                "lead_id": lead_id,
                "channel": "web",
                "status": "active",
                "created_at": now,
                "updated_at": now,
            }
            demo_store.conversations.append(conv)

        # 3. Store visitor message
        demo_store.messages.append(
            {
                "id": str(uuid.uuid4()),
                "conversation_id": conv["id"],
                "sender_type": "visitor",
                "content": payload.message,
                "metadata_json": {},
                "created_at": now,
            }
        )

        # 4. Run AI extraction + qualification on full conversation
        history = [m for m in demo_store.messages if m["conversation_id"] == conv["id"]]
        full_visitor_text = "\n".join(
            m["content"] for m in history if m["sender_type"] == "visitor"
        )
        extracted = extract_requirements(full_visitor_text)
        if payload.full_name and not extracted.contact_name:
            extracted.contact_name = payload.full_name
        if payload.email and not extracted.contact_email:
            extracted.contact_email = payload.email
        if payload.phone and not extracted.contact_phone:
            extracted.contact_phone = payload.phone

        hot_t = demo_store.company_settings.get("hot_score_threshold", 70)
        warm_t = demo_store.company_settings.get("warm_score_threshold", 40)
        qualification = qualify_lead(extracted, hot_threshold=hot_t, warm_threshold=warm_t)

        # 5. Link or update customer if contact info captured
        customer_id = conv.get("customer_id")
        if (extracted.contact_email or extracted.contact_name or extracted.contact_phone) and not customer_id:
            existing_cust = None
            if extracted.contact_email:
                existing_cust = next(
                    (c for c in demo_store.customers if c.get("email") == extracted.contact_email),
                    None,
                )
            if existing_cust:
                customer_id = existing_cust["id"]
            else:
                customer_id = str(uuid.uuid4())
                demo_store.customers.append(
                    {
                        "id": customer_id,
                        "full_name": extracted.contact_name or "Website Prospect",
                        "email": extracted.contact_email,
                        "phone": extracted.contact_phone,
                        "company_name": extracted.company_name,
                        "source": "web_chat",
                        "created_at": now,
                        "updated_at": now,
                    }
                )
            visitor["linked_customer_id"] = customer_id
            conv["customer_id"] = customer_id

        # 6. Update lead record
        lead = next((l for l in demo_store.leads if l["id"] == conv["lead_id"]), None)
        if lead:
            lead.update(
                {
                    "customer_id": customer_id,
                    "service_type": extracted.service_type,
                    "budget_inr": extracted.budget_inr,
                    "budget_text": extracted.budget_text,
                    "timeline": extracted.timeline,
                    "requirements_json": extracted.model_dump(),
                    "lead_score": qualification.score,
                    "temperature": qualification.temperature,
                    "score_reason": qualification.score_reason,
                    "status": "qualified" if qualification.temperature == "hot" else "qualifying",
                    "updated_at": now,
                }
            )
            demo_store.activities.append(
                {
                    "id": str(uuid.uuid4()),
                    "lead_id": lead["id"],
                    "customer_id": customer_id,
                    "actor_type": "ai",
                    "actor_id": None,
                    "action": "ai_qualification_updated",
                    "details_json": {
                        "score": qualification.score,
                        "temperature": qualification.temperature,
                    },
                    "created_at": now,
                }
            )

        # 7. Generate AI reply
        reply_text = generate_sales_reply(history, payload.message, extracted, qualification)
        demo_store.messages.append(
            {
                "id": str(uuid.uuid4()),
                "conversation_id": conv["id"],
                "sender_type": "ai",
                "content": reply_text,
                "metadata_json": {"next_best_action": qualification.next_best_action},
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        )

        return ChatMessageResponse(
            conversation_id=conv["id"],
            lead_id=conv["lead_id"],
            reply=reply_text,
            extracted=extracted,
            qualification=qualification,
            offer_booking=qualification.next_best_action == "offer_consultation"
            or qualification.score >= hot_t,
        )

    # Production Supabase path
    supabase = get_supabase_admin()
    vis_res = (
        supabase.table("visitors")
        .select("*")
        .eq("visitor_token", payload.visitor_token)
        .limit(1)
        .execute()
    )
    if vis_res.data:
        visitor = vis_res.data[0]
        supabase.table("visitors").update({"last_seen_at": now}).eq("id", visitor["id"]).execute()
    else:
        visitor = (
            supabase.table("visitors")
            .insert(
                {
                    "visitor_token": payload.visitor_token,
                    "consent_given": payload.consent_given,
                    "first_seen_at": now,
                    "last_seen_at": now,
                }
            )
            .execute()
            .data[0]
        )

    conv: dict[str, Any] | None = None
    if payload.conversation_id:
        c_res = (
            supabase.table("conversations")
            .select("*")
            .eq("id", payload.conversation_id)
            .limit(1)
            .execute()
        )
        if c_res.data:
            conv = c_res.data[0]
    if not conv:
        lead = (
            supabase.table("leads")
            .insert(
                {
                    "visitor_id": visitor["id"],
                    "customer_id": visitor.get("linked_customer_id"),
                    "service_type": "unknown",
                    "status": "new",
                }
            )
            .execute()
            .data[0]
        )
        conv = (
            supabase.table("conversations")
            .insert(
                {
                    "visitor_id": visitor["id"],
                    "customer_id": visitor.get("linked_customer_id"),
                    "lead_id": lead["id"],
                    "channel": "web",
                    "status": "active",
                }
            )
            .execute()
            .data[0]
        )

    supabase.table("messages").insert(
        {
            "conversation_id": conv["id"],
            "sender_type": "visitor",
            "content": payload.message,
        }
    ).execute()

    history = (
        supabase.table("messages")
        .select("*")
        .eq("conversation_id", conv["id"])
        .order("created_at", desc=False)
        .execute()
        .data
    )
    full_visitor_text = "\n".join(m["content"] for m in history if m["sender_type"] == "visitor")
    extracted = extract_requirements(full_visitor_text)
    if payload.full_name and not extracted.contact_name:
        extracted.contact_name = payload.full_name
    if payload.email and not extracted.contact_email:
        extracted.contact_email = payload.email
    if payload.phone and not extracted.contact_phone:
        extracted.contact_phone = payload.phone

    qualification = qualify_lead(extracted)

    customer_id = conv.get("customer_id")
    if (extracted.contact_email or extracted.contact_name) and not customer_id:
        cust = (
            supabase.table("customers")
            .insert(
                {
                    "full_name": extracted.contact_name or "Website Prospect",
                    "email": extracted.contact_email,
                    "phone": extracted.contact_phone,
                    "company_name": extracted.company_name,
                    "source": "web_chat",
                }
            )
            .execute()
            .data[0]
        )
        customer_id = cust["id"]
        supabase.table("visitors").update({"linked_customer_id": customer_id}).eq("id", visitor["id"]).execute()
        supabase.table("conversations").update({"customer_id": customer_id}).eq("id", conv["id"]).execute()

    supabase.table("leads").update(
        {
            "customer_id": customer_id,
            "service_type": extracted.service_type,
            "budget_inr": extracted.budget_inr,
            "budget_text": extracted.budget_text,
            "timeline": extracted.timeline,
            "requirements_json": extracted.model_dump(),
            "lead_score": qualification.score,
            "temperature": qualification.temperature,
            "score_reason": qualification.score_reason,
            "status": "qualified" if qualification.temperature == "hot" else "qualifying",
        }
    ).eq("id", conv["lead_id"]).execute()

    reply_text = generate_sales_reply(history, payload.message, extracted, qualification)
    supabase.table("messages").insert(
        {
            "conversation_id": conv["id"],
            "sender_type": "ai",
            "content": reply_text,
            "metadata_json": {"next_best_action": qualification.next_best_action},
        }
    ).execute()

    return ChatMessageResponse(
        conversation_id=conv["id"],
        lead_id=conv["lead_id"],
        reply=reply_text,
        extracted=extracted,
        qualification=qualification,
        offer_booking=qualification.next_best_action == "offer_consultation"
        or qualification.score >= 70,
    )


@router.get("/api/v1/chat/history/{conversation_id}")
def get_chat_history(
    conversation_id: str,
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    if settings.demo_mode and not settings.has_supabase:
        return [
            m
            for m in sorted(demo_store.messages, key=lambda x: x["created_at"])
            if m["conversation_id"] == conversation_id
        ]
    supabase = get_supabase_admin()
    return (
        supabase.table("messages")
        .select("*")
        .eq("conversation_id", conversation_id)
        .order("created_at", desc=False)
        .execute()
        .data
    )


@router.get("/api/v1/conversations")
def list_conversations(
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    if settings.demo_mode and not settings.has_supabase:
        result = []
        for conv in sorted(demo_store.conversations, key=lambda c: c["updated_at"], reverse=True):
            msgs = [m for m in demo_store.messages if m["conversation_id"] == conv["id"]]
            cust = next((c for c in demo_store.customers if c["id"] == conv.get("customer_id")), None)
            lead = next((l for l in demo_store.leads if l["id"] == conv.get("lead_id")), None)
            result.append(
                {
                    **conv,
                    "customer": cust,
                    "lead": lead,
                    "last_message": msgs[-1]["content"] if msgs else "",
                    "message_count": len(msgs),
                }
            )
        return result

    supabase = get_supabase_admin()
    convs = (
        supabase.table("conversations")
        .select("*")
        .order("updated_at", desc=True)
        .limit(50)
        .execute()
        .data
    )
    return convs


@router.post("/api/v1/conversations/{conversation_id}/reply")
def staff_reply(
    conversation_id: str,
    payload: StaffReplyRequest,
    staff: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    if settings.demo_mode and not settings.has_supabase:
        conv = next((c for c in demo_store.conversations if c["id"] == conversation_id), None)
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
        msg = {
            "id": str(uuid.uuid4()),
            "conversation_id": conversation_id,
            "sender_type": "staff",
            "content": payload.message,
            "metadata_json": {"staff_id": staff.id, "staff_name": staff.full_name},
            "created_at": now,
        }
        demo_store.messages.append(msg)
        conv["status"] = "handed_off"
        conv["updated_at"] = now
        return msg

    supabase = get_supabase_admin()
    msg = (
        supabase.table("messages")
        .insert(
            {
                "conversation_id": conversation_id,
                "sender_type": "staff",
                "content": payload.message,
                "metadata_json": {"staff_id": staff.id, "staff_name": staff.full_name},
            }
        )
        .execute()
        .data[0]
    )
    supabase.table("conversations").update({"status": "handed_off"}).eq("id", conversation_id).execute()
    return msg
