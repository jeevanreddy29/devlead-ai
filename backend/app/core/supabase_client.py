from functools import lru_cache
from supabase import Client, create_client

from app.core.config import get_settings


@lru_cache
def get_supabase_admin() -> Client:
    """Return a service-role Supabase client for trusted backend operations."""
    settings = get_settings()
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be configured in .env"
        )
    return create_client(settings.supabase_url, settings.supabase_service_role_key)
