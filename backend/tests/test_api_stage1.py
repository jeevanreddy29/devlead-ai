from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import jwt

from app.core.config import Settings, get_settings
from app.main import app

TEST_JWT_SECRET = "super-secret-test-jwt-key-32-chars-minimum"


def get_test_settings() -> Settings:
    return Settings(
        app_name="DevLead AI Test",
        app_env="test",
        supabase_url="https://example.supabase.co",
        supabase_anon_key="anon-key",
        supabase_service_role_key="service-role-key",
        supabase_jwt_secret=TEST_JWT_SECRET,
        openai_api_key="sk-test",
    )


def make_staff_token(user_id: str = "staff-123") -> str:
    return jwt.encode(
        {"sub": user_id, "aud": "authenticated"},
        TEST_JWT_SECRET,
        algorithm="HS256",
    )


def test_health_check() -> None:
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_leads_requires_auth() -> None:
    client = TestClient(app)
    res = client.get("/api/v1/leads")
    assert res.status_code == 401


def test_leads_list_authenticated() -> None:
    app.dependency_overrides[get_settings] = get_test_settings
    token = make_staff_token()

    mock_supabase = MagicMock()
    # First call: staff_profiles lookup in get_current_staff
    staff_exec = SimpleNamespace(
        data=[
            {
                "id": "staff-123",
                "email": "sales@devlead.ai",
                "full_name": "Alex Sales",
                "role": "sales",
                "is_active": True,
            }
        ]
    )
    # Second call: leads list query
    leads_exec = SimpleNamespace(data=[])

    staff_chain = MagicMock()
    staff_chain.select.return_value.eq.return_value.limit.return_value.execute.return_value = (
        staff_exec
    )
    leads_chain = MagicMock()
    leads_chain.select.return_value.order.return_value.range.return_value.execute.return_value = (
        leads_exec
    )

    mock_supabase.table.side_effect = [staff_chain, leads_chain]

    with patch("app.core.auth.get_supabase_admin", return_value=mock_supabase), patch(
        "app.routers.leads.get_supabase_admin", return_value=mock_supabase
    ):
        client = TestClient(app)
        res = client.get("/api/v1/leads", headers={"Authorization": f"Bearer {token}"})

    app.dependency_overrides.clear()
    assert res.status_code == 200
    assert res.json() == []
