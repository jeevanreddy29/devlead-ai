from datetime import datetime, timezone
from functools import lru_cache
from typing import Any
import uuid
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from jwt import PyJWKClient

from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.core.supabase_client import get_supabase_admin

bearer_scheme = HTTPBearer(auto_error=False)


class StaffUser:
    """Authenticated CRM staff member."""

    def __init__(self, user_id: str, email: str, role: str, full_name: str):
        self.id = user_id
        self.email = email
        self.role = role
        self.full_name = full_name


class CustomerUser:
    """Authenticated customer account linked to Supabase Auth."""

    def __init__(self, auth_user_id: str, customer_id: str, email: str, full_name: str | None):
        self.auth_user_id = auth_user_id
        self.customer_id = customer_id
        self.email = email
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


def get_current_customer(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> CustomerUser:
    """Authenticate a registered customer via Supabase Auth and ensure a linked customer profile."""
    if settings.demo_mode and not settings.has_supabase:
        c = demo_store.customers[0]
        return CustomerUser(
            auth_user_id="demo-auth-customer-1",
            customer_id=c["id"],
            email=c.get("email") or "rahul@urbanthreads.in",
            full_name=c.get("full_name"),
        )

    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer authentication token.",
        )

    payload = decode_supabase_jwt(credentials.credentials, settings)
    auth_user_id = payload.get("sub")
    email = (payload.get("email") or "").lower()
    full_name = (payload.get("user_metadata") or {}).get("full_name")
    if not auth_user_id or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing user identity claims.",
        )

    supabase = get_supabase_admin()
    res = (
        supabase.table("customers")
        .select("*")
        .eq("auth_user_id", auth_user_id)
        .limit(1)
        .execute()
    )
    if res.data:
        cust = res.data[0]
        return CustomerUser(
            auth_user_id=auth_user_id,
            customer_id=cust["id"],
            email=cust.get("email") or email,
            full_name=cust.get("full_name") or full_name,
        )

    # Link existing unverified customer row by verified email, or create new profile
    by_email = (
        supabase.table("customers")
        .select("*")
        .eq("email", email)
        .limit(1)
        .execute()
    )
    if by_email.data:
        existing = by_email.data[0]
        if existing.get("auth_user_id") and existing["auth_user_id"] != auth_user_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already linked to another verified account.",
            )
        updated = (
            supabase.table("customers")
            .update({"auth_user_id": auth_user_id, "full_name": existing.get("full_name") or full_name})
            .eq("id", existing["id"])
            .execute()
            .data[0]
        )
        return CustomerUser(
            auth_user_id=auth_user_id,
            customer_id=updated["id"],
            email=email,
            full_name=updated.get("full_name"),
        )

    now = datetime.now(timezone.utc).isoformat()
    created = (
        supabase.table("customers")
        .insert(
            {
                "id": str(uuid.uuid4()),
                "auth_user_id": auth_user_id,
                "email": email,
                "full_name": full_name or email.split("@")[0],
                "source": "customer_signup",
                "created_at": now,
                "updated_at": now,
            }
        )
        .execute()
        .data[0]
    )
    return CustomerUser(
        auth_user_id=auth_user_id,
        customer_id=created["id"],
        email=email,
        full_name=created.get("full_name"),
    )
