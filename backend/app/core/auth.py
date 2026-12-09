from functools import lru_cache
from typing import Any
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from jwt import PyJWKClient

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


@lru_cache
def _get_jwk_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url)


def decode_supabase_jwt(token: str, settings: Settings) -> dict[str, Any]:
    """Validate and decode a Supabase Auth JWT (supports ECC/JWKS and Legacy HS256)."""
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg", "HS256")

        if alg in ("ES256", "RS256") and settings.supabase_url:
            jwks_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
            signing_key = _get_jwk_client(jwks_url).get_signing_key_from_jwt(token)
            return jwt.decode(
                token,
                signing_key.key,
                algorithms=[alg],
                audience="authenticated",
            )

        if not settings.supabase_jwt_secret:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="SUPABASE_JWT_SECRET is not configured for HS256 tokens.",
            )
        return jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience="authenticated",
        )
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


def require_roles(*allowed_roles: str):
    """Dependency factory enforcing RBAC on CRM endpoints."""

    def _role_guard(staff: StaffUser = Depends(get_current_staff)) -> StaffUser:
        if staff.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{staff.role}' lacks permission for this action.",
            )
        return staff

    return _role_guard
