from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from app.ai.extractor import extract_requirements
from app.ai.qualifier import qualify_lead
from app.core.auth import StaffUser, get_current_staff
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

        # 5. Follow-up draft & dry-run send (no RESEND_API_KEY configured)
        draft = client.post("/api/v1/followups/draft", json={"lead_id": lead_id}).json()
        assert draft["status"] == "draft"
        sent = client.post(f"/api/v1/followups/{draft['id']}/send").json()
        assert sent["status"] == "dry_run"
        assert sent["delivery_mode"] == "dry_run"

        # 5b. History authorization checks
        assert client.get(f"/api/v1/chat/history/{data['conversation_id']}?visitor_token=wrong-vis").status_code == 403
        assert client.get(f"/api/v1/chat/history/{data['conversation_id']}?visitor_token=vis-e2e-001").status_code == 200

        # 6. Returning visitor restores conversation history
        restored = client.get("/api/v1/chat/visitor/vis-e2e-001/active")
        assert restored.status_code == 200
        restored_data = restored.json()
        assert restored_data["conversation_id"] == data["conversation_id"]
        assert len(restored_data["messages"]) >= 2

        # 7. Ownership check: another visitor cannot hijack conversation_id
        hijack = client.post(
            "/api/v1/chat/message",
            json={
                "visitor_token": "vis-other-999",
                "conversation_id": data["conversation_id"],
                "message": "Trying to access another conversation",
            },
        )
        assert hijack.status_code == 403

        # 8. Overlap check: booking 15 mins after an existing 30-min slot returns 409
        overlap_dt = (
            datetime.fromisoformat(chosen.replace("Z", "+00:00")) + timedelta(minutes=15)
        ).isoformat()
        overlap_res = client.post(
            "/api/v1/appointments/book",
            json={"lead_id": lead_id, "scheduled_at": overlap_dt, "duration_mins": 30},
        )
        assert overlap_res.status_code == 409
    finally:
        app.dependency_overrides.clear()


def test_duplicate_customer_email_links_existing_customer() -> None:
    demo_store.reset()
    app.dependency_overrides[get_settings] = get_demo_settings
    client = TestClient(app)
    try:
        initial_count = len(demo_store.customers)
        # Existing demo customer Rahul has email rahul@urbanthreads.in
        res = client.post(
            "/api/v1/chat/message",
            json={
                "visitor_token": "vis-new-device-rahul",
                "message": "Hi, I need a mobile app. Email: rahul@urbanthreads.in",
                "consent_given": True,
            },
        )
        assert res.status_code == 200
        assert len(demo_store.customers) == initial_count
    finally:
        app.dependency_overrides.clear()


def test_rbac_role_enforcement() -> None:
    demo_store.reset()
    app.dependency_overrides[get_settings] = get_demo_settings
    client = TestClient(app)
    try:
        # Viewer cannot update settings or leads
        app.dependency_overrides[get_current_staff] = lambda: StaffUser(
            "u-view", "viewer@devlead.ai", "viewer", "Viewer"
        )
        assert client.patch("/api/v1/settings", json={"company_name": "Hack"}).status_code == 403
        assert (
            client.patch(
                f"/api/v1/leads/{demo_store.leads[0]['id']}",
                json={"status": "won"},
            ).status_code
            == 403
        )

        # Sales can update leads but cannot update admin settings
        app.dependency_overrides[get_current_staff] = lambda: StaffUser(
            "u-sales", "sales@devlead.ai", "sales", "Sales"
        )
        assert client.patch("/api/v1/settings", json={"company_name": "Hack"}).status_code == 403
        assert (
            client.patch(
                f"/api/v1/leads/{demo_store.leads[0]['id']}",
                json={"status": "won"},
            ).status_code
            == 200
        )

        # Admin can update settings and invite staff
        app.dependency_overrides[get_current_staff] = lambda: StaffUser(
            "u-admin", "admin@devlead.ai", "admin", "Admin"
        )
        assert client.patch("/api/v1/settings", json={"company_name": "DevLead Pro"}).status_code == 200
        assert (
            client.post(
                "/api/v1/staff/invite",
                json={"email": "new@devlead.ai", "full_name": "New Sales", "role": "sales"},
            ).status_code
            == 201
        )

        # Customer portal endpoint works
        portal = client.get("/api/v1/customers/me")
        assert portal.status_code == 200
        assert "leads" in portal.json()
    finally:
        app.dependency_overrides.clear()


def test_production_disables_demo_mode_and_advanced_crm_features() -> None:
    prod_settings = Settings(app_env="production", demo_mode=True, supabase_url="", supabase_service_role_key="")
    assert prod_settings.is_demo_active is False

    demo_store.reset()
    app.dependency_overrides[get_settings] = get_demo_settings
    client = TestClient(app)
    try:
        lead_id = demo_store.leads[0]["id"]

        # Lead notes
        note_res = client.post(f"/api/v1/leads/{lead_id}/notes", json={"content": "Needs UPI integration"})
        assert note_res.status_code == 201
        notes = client.get(f"/api/v1/leads/{lead_id}/notes").json()
        assert any("UPI integration" in n["content"] for n in notes)

        # CSV export
        csv_res = client.get("/api/v1/leads/export/csv")
        assert csv_res.status_code == 200
        assert "workflow_stage" in csv_res.text

        # AI proposal generation advances workflow_stage
        prop_res = client.post(f"/api/v1/leads/{lead_id}/proposal")
        assert prop_res.status_code == 200
        assert prop_res.json()["workflow_stage"] == "proposal_generated"

        # Customer profile edit
        patch_cust = client.patch("/api/v1/customers/me", json={"company_name": "UrbanThreads Pro"})
        assert patch_cust.status_code == 200
        assert patch_cust.json()["company_name"] == "UrbanThreads Pro"
    finally:
        app.dependency_overrides.clear()
