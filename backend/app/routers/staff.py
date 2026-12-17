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


class StaffUpdateRequest(BaseModel):
    role: Literal["admin", "sales", "viewer"] | None = None
    is_active: bool | None = None


@router.get("/me")
def get_my_staff_profile(staff: StaffUser = Depends(get_current_staff)) -> dict[str, Any]:
    """Verify and return the currently authenticated CRM staff member."""
    return {
        "id": staff.id,
        "email": staff.email,
        "full_name": staff.full_name,
        "role": staff.role,
    }


@router.get("")
def list_staff_members(
    _: StaffUser = Depends(get_current_staff),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    """List CRM staff profiles for lead assignment and admin management."""
    if settings.is_demo_active:
        return [
            {
                "id": "00000000-0000-0000-0000-000000000099",
                "email": "demo@devlead.ai",
                "full_name": "Demo Sales Lead",
                "role": "admin",
                "is_active": True,
            }
        ]

    supabase = get_supabase_admin()
    return (
        supabase.table("staff_profiles")
        .select("id, email, full_name, role, is_active, created_at")
        .order("created_at", desc=False)
        .execute()
        .data
    )


@router.patch("/{staff_id}")
def update_staff_member(
    staff_id: str,
    payload: StaffUpdateRequest,
    current_staff: StaffUser = Depends(require_roles("admin")),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Admin-only endpoint to change a staff member's role or active status."""
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No updates provided.")
    if staff_id == current_staff.id and updates.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot deactivate your own admin account.",
        )

    if settings.is_demo_active:
        return {"id": staff_id, **updates}

    supabase = get_supabase_admin()
    res = supabase.table("staff_profiles").update(updates).eq("id", staff_id).execute()
    if not res.data:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Staff profile not found.")
    return res.data[0]


@router.post("/invite", status_code=status.HTTP_201_CREATED)
def invite_staff_member(
    payload: StaffInviteRequest,
    _: StaffUser = Depends(require_roles("admin")),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """Admin-only endpoint to invite a CRM staff member and assign their role."""
    if settings.is_demo_active:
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
