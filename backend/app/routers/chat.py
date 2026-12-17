from collections import defaultdict, deque
from datetime import datetime, timezone
import time
import uuid
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field

from app.ai.orchestrator import orchestrator
from app.core.auth import (
    StaffUser,
    bearer_scheme,
    decode_supabase_jwt,
    get_current_staff,
    require_roles,
)
from fastapi.security import HTTPAuthorizationCredentials
from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin
from app.schemas.ai import ExtractedRequirements, QualificationResult

router = APIRouter(tags=["chat"])

# Sliding-window rate limiter: max 20 messages per 60 seconds per visitor/IP
_RATE_WINDOW_SECS = 60
_RATE_MAX_REQUESTS = 20
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def _enforce_rate_limit(key: str) -> None:
    now = time.monotonic()
    bucket = _rate_buckets[key]
    while bucket and now - bucket[0] > _RATE_WINDOW_SECS:
        bucket.popleft()
    if len(bucket) >= _RATE_MAX_REQUESTS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many messages sent. Please wait a minute before trying again.",
        )
    bucket.append(now)


class ChatMessageRequest(BaseModel):
    visitor_token: str = Field(..., min_length=3, max_length=128)
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_id: str | None = None
    force_new: bool = False
    full_name: str | None = Field(default=None, max_length=120)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=40)
    consent_given: bool = False


class ChatMessageResponse(BaseModel):
    conversation_id: str
    lead_id: str
    reply: str
    extracted: ExtractedRequirements
    qualification: QualificationResult
    offer_booking: bool
    stages_executed: list[str] = Field(default_factory=list)


class StaffReplyRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


@router.get("/api/v1/chat/visitor/{visitor_token}/active")
def get_active_visitor_session(
    visitor_token: str,
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Restore a returning visitor's latest active conversation, messages, and lead status."""
    if settings.demo_mode and not settings.has_supabase:
        visitor = next(
            (v for v in demo_store.visitors if v["visitor_token"] == visitor_token),
            None,
        )
        if not visitor:
            return {"visitor": None, "conversation_id": None, "lead": None, "messages": []}

        convs = [
            c
            for c in sorted(demo_store.conversations, key=lambda x: x["updated_at"], reverse=True)
            if c.get("visitor_id") == visitor["id"] and c.get("status") == "active"
        ]
        if not convs:
            return {"visitor": visitor, "conversation_id": None, "lead": None, "messages": []}

        conv = convs[0]
        msgs = [
            m
            for m in sorted(demo_store.messages, key=lambda x: x["created_at"])
            if m["conversation_id"] == conv["id"]
        ]
        lead = next((l for l in demo_store.leads if l["id"] == conv.get("lead_id")), None)
        return {
            "visitor": visitor,
            "conversation_id": conv["id"],
            "lead": lead,
            "messages": msgs,
        }

    supabase = get_supabase_admin()
    vis_res = (
        supabase.table("visitors")
        .select("*")
        .eq("visitor_token", visitor_token)
        .limit(1)
        .execute()
    )
    if not vis_res.data:
        return {"visitor": None, "conversation_id": None, "lead": None, "messages": []}

    visitor = vis_res.data[0]
    conv_res = (
        supabase.table("conversations")
        .select("*")
        .eq("visitor_id", visitor["id"])
        .eq("status", "active")
        .order("updated_at", desc=True)
        .limit(1)
        .execute()
    )
    if not conv_res.data:
        return {"visitor": visitor, "conversation_id": None, "lead": None, "messages": []}

    conv = conv_res.data[0]
    msgs = (
        supabase.table("messages")
        .select("*")
        .eq("conversation_id", conv["id"])
        .order("created_at", desc=False)
        .execute()
        .data
    )
    lead = None
    if conv.get("lead_id"):
        l_res = supabase.table("leads").select("*").eq("id", conv["lead_id"]).limit(1).execute()
        lead = l_res.data[0] if l_res.data else None

    return {
        "visitor": visitor,
        "conversation_id": conv["id"],
        "lead": lead,
        "messages": msgs,
    }


@router.post("/api/v1/chat/message", response_model=ChatMessageResponse)
def send_chat_message(
    payload: ChatMessageRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
) -> ChatMessageResponse:
    """Process a visitor chat message through the 4-stage AI orchestrator."""
    client_ip = request.client.host if request.client else "unknown"
    _enforce_rate_limit(f"{payload.visitor_token}:{client_ip}")

    now = datetime.now(timezone.utc).isoformat()
    clean_message = payload.message.strip()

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
                "consent_at": now if payload.consent_given else None,
                "user_agent": request.headers.get("user-agent"),
                "first_seen_at": now,
                "last_seen_at": now,
            }
            demo_store.visitors.append(visitor)
        else:
            visitor["last_seen_at"] = now
            if payload.consent_given and not visitor.get("consent_given"):
                visitor["consent_given"] = True
                visitor["consent_at"] = now

        # 2. Resolve or create conversation (verify ownership!)
        conv = None
        if payload.conversation_id and not payload.force_new:
            conv = next(
                (c for c in demo_store.conversations if c["id"] == payload.conversation_id),
                None,
            )
            if conv and conv.get("visitor_id") != visitor["id"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Conversation does not belong to this visitor.",
                )
        if not conv and not payload.force_new:
            conv = next(
                (
                    c
                    for c in sorted(demo_store.conversations, key=lambda x: x["updated_at"], reverse=True)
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
                "content": clean_message,
                "metadata_json": {},
                "created_at": now,
            }
        )

        # 4. Run 4-stage AI orchestrator
        history = [m for m in demo_store.messages if m["conversation_id"] == conv["id"]]
        hot_t = demo_store.company_settings.get("hot_score_threshold", 70)
        warm_t = demo_store.company_settings.get("warm_score_threshold", 40)
        orch_out = orchestrator.run(
            history=history,
            latest_message=clean_message,
            hot_threshold=hot_t,
            warm_threshold=warm_t,
            known_name=payload.full_name,
            known_email=payload.email,
            known_phone=payload.phone,
        )
        extracted = orch_out.extracted
        qualification = orch_out.qualification

        # 5. Deduplicate & link customer by email
        customer_id = conv.get("customer_id") or visitor.get("linked_customer_id")
        if (extracted.contact_email or extracted.contact_name or extracted.contact_phone) and not customer_id:
            existing_cust = None
            if extracted.contact_email:
                email_lower = extracted.contact_email.lower()
                existing_cust = next(
                    (
                        c
                        for c in demo_store.customers
                        if (c.get("email") or "").lower() == email_lower
                    ),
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
                        "email": extracted.contact_email.lower() if extracted.contact_email else None,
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
                    "workflow_stage": "lead_qualified" if qualification.score >= warm_t else "lead_created",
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
                        "stages": orch_out.stages_executed,
                    },
                    "created_at": now,
                }
            )

        conv["updated_at"] = now
        demo_store.messages.append(
            {
                "id": str(uuid.uuid4()),
                "conversation_id": conv["id"],
                "sender_type": "ai",
                "content": orch_out.reply,
                "metadata_json": {"next_best_action": qualification.next_best_action},
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        )

        return ChatMessageResponse(
            conversation_id=conv["id"],
            lead_id=conv["lead_id"],
            reply=orch_out.reply,
            extracted=extracted,
            qualification=qualification,
            offer_booking=orch_out.offer_booking,
            stages_executed=orch_out.stages_executed,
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
        vis_updates: dict[str, Any] = {"last_seen_at": now}
        if payload.consent_given and not visitor.get("consent_given"):
            vis_updates["consent_given"] = True
            vis_updates["consent_at"] = now
        supabase.table("visitors").update(vis_updates).eq("id", visitor["id"]).execute()
    else:
        visitor = (
            supabase.table("visitors")
            .insert(
                {
                    "visitor_token": payload.visitor_token,
                    "consent_given": payload.consent_given,
                    "consent_at": now if payload.consent_given else None,
                    "user_agent": request.headers.get("user-agent"),
                    "first_seen_at": now,
                    "last_seen_at": now,
                }
            )
            .execute()
            .data[0]
        )

    conv: dict[str, Any] | None = None
    if payload.conversation_id and not payload.force_new:
        c_res = (
            supabase.table("conversations")
            .select("*")
            .eq("id", payload.conversation_id)
            .limit(1)
            .execute()
        )
        if c_res.data:
            conv = c_res.data[0]
            if conv.get("visitor_id") != visitor["id"]:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Conversation does not belong to this visitor.",
                )
    if not conv and not payload.force_new:
        c_res = (
            supabase.table("conversations")
            .select("*")
            .eq("visitor_id", visitor["id"])
            .eq("status", "active")
            .order("updated_at", desc=True)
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
            "content": clean_message,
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
    orch_out = orchestrator.run(
        history=history,
        latest_message=clean_message,
        known_name=payload.full_name,
        known_email=payload.email,
        known_phone=payload.phone,
    )
    extracted = orch_out.extracted
    qualification = orch_out.qualification

    # Deduplicate customer by email before inserting
    customer_id = conv.get("customer_id") or visitor.get("linked_customer_id")
    if (extracted.contact_email or extracted.contact_name or extracted.contact_phone) and not customer_id:
        normalized_email = extracted.contact_email.lower() if extracted.contact_email else None
        existing_cust = None
        if normalized_email:
            ec_res = (
                supabase.table("customers")
                .select("*")
                .eq("email", normalized_email)
                .limit(1)
                .execute()
            )
            if ec_res.data:
                existing_cust = ec_res.data[0]
        if existing_cust:
            if not existing_cust.get("auth_user_id"):
                customer_id = existing_cust["id"]
        else:
            try:
                cust = (
                    supabase.table("customers")
                    .insert(
                        {
                            "full_name": extracted.contact_name or "Website Prospect",
                            "email": normalized_email,
                            "phone": extracted.contact_phone,
                            "company_name": extracted.company_name,
                            "source": "web_chat",
                        }
                    )
                    .execute()
                    .data[0]
                )
                customer_id = cust["id"]
            except Exception:
                # Concurrent insert race: re-fetch unverified record if present
                if normalized_email:
                    retry_res = (
                        supabase.table("customers")
                        .select("id, auth_user_id")
                        .eq("email", normalized_email)
                        .limit(1)
                        .execute()
                    )
                    if retry_res.data and not retry_res.data[0].get("auth_user_id"):
                        customer_id = retry_res.data[0]["id"]

        if customer_id:
            supabase.table("visitors").update({"linked_customer_id": customer_id}).eq(
                "id", visitor["id"]
            ).execute()
            supabase.table("conversations").update({"customer_id": customer_id}).eq(
                "id", conv["id"]
            ).execute()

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
            "workflow_stage": "lead_qualified" if qualification.score >= 40 else "lead_created",
        }
    ).eq("id", conv["lead_id"]).execute()

    supabase.table("messages").insert(
        {
            "conversation_id": conv["id"],
            "sender_type": "ai",
            "content": orch_out.reply,
            "metadata_json": {"next_best_action": qualification.next_best_action},
        }
    ).execute()

    return ChatMessageResponse(
        conversation_id=conv["id"],
        lead_id=conv["lead_id"],
        reply=orch_out.reply,
        extracted=extracted,
        qualification=qualification,
        offer_booking=orch_out.offer_booking,
        stages_executed=orch_out.stages_executed,
    )


@router.get("/api/v1/chat/history/{conversation_id}")
def get_chat_history(
    conversation_id: str,
    visitor_token: str | None = None,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    """Retrieve messages for a conversation only if caller owns it (visitor_token) or is authenticated."""
    is_authenticated_user = False
    auth_sub: str | None = None
    if credentials and credentials.credentials:
        payload = decode_supabase_jwt(credentials.credentials, settings)
        auth_sub = payload.get("sub")
        is_authenticated_user = bool(auth_sub)
    elif settings.demo_mode and not settings.has_supabase and not visitor_token:
        # In local demo mode without visitor_token, staff inbox calls without bearer token
        is_authenticated_user = True

    if not visitor_token and not is_authenticated_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Provide a valid visitor_token or authentication token.",
        )

    if settings.demo_mode and not settings.has_supabase:
        conv = next((c for c in demo_store.conversations if c["id"] == conversation_id), None)
        if not conv:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
        if visitor_token and not is_authenticated_user:
            visitor = next(
                (v for v in demo_store.visitors if v["visitor_token"] == visitor_token),
                None,
            )
            if not visitor or conv.get("visitor_id") != visitor["id"]:
                raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
        return [
            m
            for m in sorted(demo_store.messages, key=lambda x: x["created_at"])
            if m["conversation_id"] == conversation_id
        ]

    supabase = get_supabase_admin()
    conv_res = (
        supabase.table("conversations")
        .select("*")
        .eq("id", conversation_id)
        .limit(1)
        .execute()
    )
    if not conv_res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    conv = conv_res.data[0]

    authorized = False
    if visitor_token:
        vis_res = (
            supabase.table("visitors")
            .select("id")
            .eq("visitor_token", visitor_token)
            .limit(1)
            .execute()
        )
        if vis_res.data and conv.get("visitor_id") == vis_res.data[0]["id"]:
            authorized = True

    if not authorized and auth_sub:
        staff_res = (
            supabase.table("staff_profiles")
            .select("id")
            .eq("id", auth_sub)
            .eq("is_active", True)
            .limit(1)
            .execute()
        )
        if staff_res.data:
            authorized = True
        elif conv.get("customer_id"):
            cust_res = (
                supabase.table("customers")
                .select("auth_user_id")
                .eq("id", conv["customer_id"])
                .limit(1)
                .execute()
            )
            if cust_res.data and cust_res.data[0].get("auth_user_id") == auth_sub:
                authorized = True

    if not authorized:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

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
    return (
        supabase.table("conversations")
        .select("*")
        .order("updated_at", desc=True)
        .limit(50)
        .execute()
        .data
    )


@router.post("/api/v1/conversations/{conversation_id}/reply")
def staff_reply(
    conversation_id: str,
    payload: StaffReplyRequest,
    staff: StaffUser = Depends(require_roles("admin", "sales")),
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
