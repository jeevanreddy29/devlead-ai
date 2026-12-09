from typing import Any, Literal
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr

from app.core.auth import StaffUser, get_current_staff, require_roles
from app.core.config import Settings, get_settings
from app.core.supabase_client import get_supabase_admin

router = APIRouter(prefix="/api/v1/staff", tags=["staff"])


class StaffInviteRequest(BaseModel):
    email: EmailStr
    full_name: str
    role: Literal["admin", "sales", "viewer"] = "sales"


@router.get("/me")
def get_my_staff_profile(staff: StaffUser = Depends(get_current_staff)) -> dict[str, Any]:
    """Verify and return the currently authenticated CRM staff member."""
    return {
        "id": staff.id,
        "email": staff.email,
        "full_name": staff.full_name,
        "role": staff.role,
    }


@router.post("/invite", status_code=status.HTTP_201_CREATED)
def invite_staff_member(
    payload: StaffInviteRequest,
    _: StaffUser = Depends(require_roles("admin")),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Admin-only endpoint to invite a CRM staff member and assign their role."""
    if settings.demo_mode and not settings.has_supabase:
        return {
            "invited": True,
            "email": payload.email,
            "full_name": payload.full_name,
            "role": payload.role,
            "mode": "demo",
        }

    supabase = get_supabase_admin()
    try:
        invited = supabase.auth.admin.invite_user_by_email(str(payload.email))
        user_id = invited.user.id
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to invite staff user: {exc}",
        ) from exc

    profile = (
        supabase.table("staff_profiles")
        .upsert(
            {
                "id": user_id,
                "email": str(payload.email).lower(),
                "full_name": payload.full_name,
                "role": payload.role,
                "is_active": True,
            }
        )
        .execute()
        .data[0]
    )
    return {"invited": True, "profile": profile}
