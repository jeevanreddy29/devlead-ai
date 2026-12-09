from datetime import datetime, timezone
from typing import Any
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.auth import StaffUser, get_current_staff, require_roles
from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


class CompanySettingsUpdate(BaseModel):
    company_name: str | None = None
    tagline: str | None = None
    working_hours_start: str | None = None
    working_hours_end: str | None = None
    slot_duration_mins: int | None = Field(default=None, ge=15, le=120)
    hot_score_threshold: int | None = Field(default=None, ge=50, le=95)
    warm_score_threshold: int | None = Field(default=None, ge=20, le=69)
    auto_send_followups: bool | None = None


@router.get("")
def get_company_settings(
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    if settings.demo_mode and not settings.has_supabase:
        return demo_store.company_settings

    supabase = get_supabase_admin()
    res = supabase.table("company_settings").select("*").eq("id", "default").limit(1).execute()
    if res.data:
        return res.data[0]
    return demo_store.company_settings


@router.patch("")
def update_company_settings(
    payload: CompanySettingsUpdate,
    _: StaffUser = Depends(require_roles("admin")),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    updates = payload.model_dump(exclude_unset=True)
    if settings.demo_mode and not settings.has_supabase:
        demo_store.company_settings.update(updates)
        demo_store.company_settings["updated_at"] = datetime.now(timezone.utc).isoformat()
        return demo_store.company_settings

    supabase = get_supabase_admin()
    res = (
        supabase.table("company_settings")
        .upsert({"id": "default", **updates})
        .execute()
    )
    return res.data[0]
