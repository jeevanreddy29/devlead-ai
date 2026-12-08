from fastapi.testclient import TestClient

from app.ai.extractor import extract_requirements
from app.ai.qualifier import qualify_lead
from app.core.config import Settings, get_settings
from app.core.demo_store import demo_store
from app.main import app


def get_demo_settings() -> Settings:
    return Settings(
        app_name="DevLead AI Test",
        app_env="test",
        demo_mode=True,
        supabase_url="",
        supabase_service_role_key="",
        gemini_api_key="",
    )


def test_extract_ecommerce_requirements() -> None:
    app.dependency_overrides[get_settings] = get_demo_settings
    req = extract_requirements(
        "I need an e-commerce website for my clothing business. "
        "My budget is ₹1,50,000 and I want payment gateway and customer login in 6 weeks. "
        "Email me at rahul@example.com."
    )
    app.dependency_overrides.clear()
    assert req.service_type == "ecommerce"
    assert req.budget_inr == 150000.0
    assert req.timeline_weeks == 6
    assert "Payment Gateway" in req.key_features
    assert req.contact_email == "rahul@example.com"


def test_qualify_hot_vs_cold_lead() -> None:
    app.dependency_overrides[get_settings] = get_demo_settings
    hot_req = extract_requirements(
        "Need an Android and iOS mobile app. Budget 5 lakhs, timeline 8 weeks, "
        "push notifications and analytics. Contact: priya@company.in"
    )
    hot_res = qualify_lead(hot_req)
    assert hot_res.temperature == "hot"
    assert hot_res.score >= 70

    cold_req = extract_requirements("Hi, just exploring options.")
    cold_res = qualify_lead(cold_req)
    app.dependency_overrides.clear()
    assert cold_res.temperature == "cold"
    assert cold_res.score < 40


def test_end_to_end_chat_booking_and_analytics() -> None:
    demo_store.reset()
    app.dependency_overrides[get_settings] = get_demo_settings
    client = TestClient(app)
    try:
        # 1. Visitor sends chat message
        chat_res = client.post(
            "/api/v1/chat/message",
            json={
                "visitor_token": "vis-e2e-001",
                "message": "I need an e-commerce website with payment gateway and customer login. Budget 2 lakhs, launch in 6 weeks. Email: anita@shop.in",
            },
        )
        assert chat_res.status_code == 200
        data = chat_res.json()
        assert data["qualification"]["temperature"] == "hot"
        assert data["offer_booking"] is True
        lead_id = data["lead_id"]

        # 2. Fetch available slots & book consultation
        slots = client.get("/api/v1/appointments/slots?days=2").json()
        assert len(slots) > 0
        chosen = slots[0]["scheduled_at"]

        book_res = client.post(
            "/api/v1/appointments/book",
            json={"lead_id": lead_id, "scheduled_at": chosen, "duration_mins": 30},
        )
        assert book_res.status_code == 201

        # 3. Conflict check on same slot
        conflict_res = client.post(
            "/api/v1/appointments/book",
            json={"lead_id": lead_id, "scheduled_at": chosen, "duration_mins": 30},
        )
        assert conflict_res.status_code == 409

        # 4. Analytics summary reflects new lead & appointment
        summary = client.get("/api/v1/analytics/summary").json()
        assert summary["total_leads"] >= 4
        assert summary["scheduled_appointments"] >= 2

        # 5. Follow-up draft & send
        draft = client.post("/api/v1/followups/draft", json={"lead_id": lead_id}).json()
        assert draft["status"] == "draft"
        sent = client.post(f"/api/v1/followups/{draft['id']}/send").json()
        assert sent["status"] == "sent"
    finally:
        app.dependency_overrides.clear()
