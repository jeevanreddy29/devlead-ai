from datetime import datetime, timezone
import uuid
from fastapi import APIRouter

from app.core.config import get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin
from app.schemas.crm import VisitorResponse, VisitorSessionCreate

router = APIRouter(prefix="/api/v1/visitors", tags=["visitors"])


@router.post("/session", response_model=VisitorResponse)
def get_or_create_visitor_session(payload: VisitorSessionCreate) -> VisitorResponse:
    """Create or refresh an anonymous website visitor session."""
    settings = get_settings()
    token = payload.visitor_token or str(uuid.uuid4())
    now_iso = datetime.now(timezone.utc).isoformat()

    if settings.demo_mode and not settings.has_supabase:
        for v in demo_store.visitors:
            if v["visitor_token"] == token:
                v["last_seen_at"] = now_iso
                return VisitorResponse(**v)
        new_v = {
            "id": str(uuid.uuid4()),
            "visitor_token": token,
            "linked_customer_id": None,
            "consent_given": False,
            "user_agent": payload.user_agent,
            "first_seen_at": now_iso,
            "last_seen_at": now_iso,
        }
        demo_store.visitors.append(new_v)
        return VisitorResponse(**new_v)

    supabase = get_supabase_admin()
    existing = (
        supabase.table("visitors")
        .select("*")
        .eq("visitor_token", token)
        .limit(1)
        .execute()
    )

    if existing.data:
        updated = (
            supabase.table("visitors")
            .update({"last_seen_at": now_iso, "user_agent": payload.user_agent})
            .eq("visitor_token", token)
            .execute()
        )
        return VisitorResponse(**updated.data[0])

    created = (
        supabase.table("visitors")
        .insert(
            {
                "visitor_token": token,
                "user_agent": payload.user_agent,
                "first_seen_at": now_iso,
                "last_seen_at": now_iso,
            }
        )
        .execute()
    )
    return VisitorResponse(**created.data[0])
