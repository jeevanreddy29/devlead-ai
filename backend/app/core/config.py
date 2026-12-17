from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "DevLead AI API"
    app_env: str = "development"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,https://devlead-ai.vercel.app"
    demo_mode: bool = False

    # Supabase
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""

    # Google Gemini
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Outbound Email (optional Resend integration for Follow-ups)
    resend_api_key: str = ""
    email_from: str = "DevLead AI <sales@devlead.ai>"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [
            origin.strip().rstrip("/")
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]
        if "https://devlead-ai.vercel.app" not in origins:
            origins.append("https://devlead-ai.vercel.app")
        return origins

    @property
    def has_supabase(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def is_demo_active(self) -> bool:
        """Disable demo mode automatically in production environments."""
        if self.app_env.lower() == "production":
            return False
        return self.demo_mode and not self.has_supabase


@lru_cache
def get_settings() -> Settings:
    return Settings()
