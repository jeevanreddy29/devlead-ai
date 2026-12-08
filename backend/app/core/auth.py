from typing import Any
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt

from app.core.config import Settings, get_settings
from app.core.supabase_client import get_supabase_admin

bearer_scheme = HTTPBearer(auto_error=False)


class StaffUser:
    """Authenticated CRM staff member."""

    def __init__(self, user_id: str, email: str, role: str, full_name: str):
        self.id = user_id
        self.email = email
        self.role = role
        self.full_name = full_name


def decode_supabase_jwt(token: str, settings: Settings) -> dict[str, Any]:
    """Validate and decode a Supabase Auth JWT."""
    if not settings.supabase_jwt_secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="SUPABASE_JWT_SECRET is not configured on the server.",
        )
    try:
        payload = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
        return payload
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc


def get_current_staff(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> StaffUser:
    """Ensure the request comes from an active CRM staff member."""
    if settings.demo_mode and not settings.has_supabase:
        return StaffUser(
            user_id="00000000-0000-0000-0000-000000000099",
            email="demo@devlead.ai",
            role="admin",
            full_name="Demo Sales Lead",
        )

    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer authentication token.",
        )

    payload = decode_supabase_jwt(credentials.credentials, settings)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing subject claim.",
        )

    supabase = get_supabase_admin()
    result = (
        supabase.table("staff_profiles")
        .select("id, email, full_name, role, is_active")
        .eq("id", user_id)
        .limit(1)
        .execute()
    )
    if not result.data:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not registered as CRM staff.",
        )

    profile = result.data[0]
    if not profile.get("is_active", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Staff account is inactive.",
        )

    return StaffUser(
        user_id=profile["id"],
        email=profile["email"],
        role=profile["role"],
        full_name=profile["full_name"],
    )
