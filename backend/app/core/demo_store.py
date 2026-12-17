from datetime import datetime, timedelta, timezone
import uuid
from typing import Any

from app.ai.rag import load_services_knowledge


def _now_iso(offset_hours: int = 0) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=offset_hours)).isoformat()


class DemoStore:
    """In-memory seeded store for local preview & testing without external DB credentials."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        c1 = "11111111-1111-1111-1111-111111111101"
        c2 = "11111111-1111-1111-1111-111111111102"
        c3 = "11111111-1111-1111-1111-111111111103"

        l1 = "22222222-2222-2222-2222-222222222201"
        l2 = "22222222-2222-2222-2222-222222222202"
        l3 = "22222222-2222-2222-2222-222222222203"

        conv1 = "33333333-3333-3333-3333-333333333301"
        conv2 = "33333333-3333-3333-3333-333333333302"

        self.visitors: list[dict[str, Any]] = [
            {
                "id": "00000000-0000-0000-0000-000000000001",
                "visitor_token": "demo-visitor-rahul",
                "linked_customer_id": c1,
                "consent_given": True,
                "user_agent": "Mozilla/5.0",
                "first_seen_at": _now_iso(-48),
                "last_seen_at": _now_iso(-2),
            }
        ]

        self.customers: list[dict[str, Any]] = [
            {
                "id": c1,
                "full_name": "Rahul Sharma",
                "email": "rahul@urbanthreads.in",
                "phone": "+91 9876543210",
                "company_name": "UrbanThreads Clothing",
                "source": "web_chat",
                "created_at": _now_iso(-48),
                "updated_at": _now_iso(-2),
            },
            {
                "id": c2,
                "full_name": "Priya Nair",
                "email": "priya@finpulse.io",
                "phone": "+91 9822011223",
                "company_name": "FinPulse Analytics",
                "source": "web_chat",
                "created_at": _now_iso(-24),
                "updated_at": _now_iso(-5),
            },
            {
                "id": c3,
                "full_name": "Karan Mehta",
                "email": "karan@mediquick.in",
                "phone": None,
                "company_name": "MediQuick",
                "source": "web_chat",
                "created_at": _now_iso(-12),
                "updated_at": _now_iso(-12),
            },
        ]

        self.leads: list[dict[str, Any]] = [
            {
                "id": l1,
                "customer_id": c1,
                "visitor_id": self.visitors[0]["id"],
                "service_type": "ecommerce",
                "budget_inr": 150000.0,
                "budget_text": "₹1,50,000",
                "timeline": "6 weeks",
                "requirements_json": {
                    "service_type": "ecommerce",
                    "platform_targets": ["Web"],
                    "key_features": ["Payment Gateway", "Product Management", "Customer Login"],
                    "missing_info": [],
                },
                "lead_score": 88,
                "temperature": "hot",
                "score_reason": "Clear service category identified (ecommerce); Strong project budget (₹150,000); Near-term launch timeline (6 weeks); Contact details provided",
                "status": "qualified",
                "workflow_stage": "consultation_scheduled",
                "assigned_staff_id": None,
                "created_at": _now_iso(-48),
                "updated_at": _now_iso(-2),
            },
            {
                "id": l2,
                "customer_id": c2,
                "visitor_id": None,
                "service_type": "mobile_app",
                "budget_inr": 500000.0,
                "budget_text": "₹5 lakhs",
                "timeline": "3 months",
                "requirements_json": {
                    "service_type": "mobile_app",
                    "platform_targets": ["Android", "iOS"],
                    "key_features": ["Push Notifications", "Analytics"],
                    "missing_info": [],
                },
                "lead_score": 82,
                "temperature": "hot",
                "score_reason": "Clear service category identified (mobile_app); Strong project budget (₹500,000); Near-term launch timeline (3 months)",
                "status": "proposal_sent",
                "workflow_stage": "proposal_generated",
                "assigned_staff_id": None,
                "created_at": _now_iso(-24),
                "updated_at": _now_iso(-5),
            },
            {
                "id": l3,
                "customer_id": c3,
                "visitor_id": None,
                "service_type": "ai_ml",
                "budget_inr": None,
                "budget_text": None,
                "timeline": None,
                "requirements_json": {
                    "service_type": "ai_ml",
                    "platform_targets": ["Web"],
                    "key_features": ["AI Chatbot"],
                    "missing_info": ["budget", "timeline"],
                },
                "lead_score": 45,
                "temperature": "warm",
                "score_reason": "Clear service category identified (ai_ml); Budget not yet provided; Timeline not yet confirmed",
                "status": "qualifying",
                "workflow_stage": "followup_drafted",
                "assigned_staff_id": None,
                "created_at": _now_iso(-12),
                "updated_at": _now_iso(-12),
            },
        ]

        self.conversations: list[dict[str, Any]] = [
            {
                "id": conv1,
                "visitor_id": self.visitors[0]["id"],
                "customer_id": c1,
                "lead_id": l1,
                "channel": "web",
                "status": "active",
                "created_at": _now_iso(-48),
                "updated_at": _now_iso(-2),
            },
            {
                "id": conv2,
                "visitor_id": None,
                "customer_id": c3,
                "lead_id": l3,
                "channel": "web",
                "status": "active",
                "created_at": _now_iso(-12),
                "updated_at": _now_iso(-12),
            },
        ]

        self.messages: list[dict[str, Any]] = [
            {
                "id": str(uuid.uuid4()),
                "conversation_id": conv1,
                "sender_type": "visitor",
                "content": "I need an e-commerce website for my clothing business. My budget is ₹1,50,000 and I want to launch in 6 weeks.",
                "metadata_json": {},
                "created_at": _now_iso(-48),
            },
            {
                "id": str(uuid.uuid4()),
                "conversation_id": conv1,
                "sender_type": "ai",
                "content": "I'd love to help build your clothing e-commerce platform within your ₹1,50,000 budget and 6-week timeline! Do you need Razorpay/UPI payment gateway integration, product inventory management, and customer login? Also, would you like to book a free 30-minute consultation with our engineering team?",
                "metadata_json": {},
                "created_at": _now_iso(-47),
            },
            {
                "id": str(uuid.uuid4()),
                "conversation_id": conv2,
                "sender_type": "visitor",
                "content": "I want an AI chatbot for my clinic website but haven't decided on a budget yet.",
                "metadata_json": {},
                "created_at": _now_iso(-12),
            },
            {
                "id": str(uuid.uuid4()),
                "conversation_id": conv2,
                "sender_type": "ai",
                "content": "We specialize in custom AI chatbots! Typically, clinic/support chatbots range from ₹1,00,000 to ₹3,00,000 depending on appointment integration and knowledge-base size. What main tasks should the chatbot handle, and what timeline are you aiming for?",
                "metadata_json": {},
                "created_at": _now_iso(-11),
            },
        ]

        self.appointments: list[dict[str, Any]] = [
            {
                "id": "44444444-4444-4444-4444-444444444401",
                "lead_id": l1,
                "customer_id": c1,
                "assigned_staff_id": None,
                "scheduled_at": _now_iso(24),
                "duration_mins": 30,
                "meeting_link": "https://meet.google.com/devlead-demo-01",
                "status": "scheduled",
                "notes": "E-commerce clothing store architecture & Razorpay integration",
                "created_at": _now_iso(-2),
                "updated_at": _now_iso(-2),
            }
        ]

        self.activities: list[dict[str, Any]] = [
            {
                "id": str(uuid.uuid4()),
                "lead_id": l1,
                "customer_id": c1,
                "actor_type": "ai",
                "actor_id": None,
                "action": "lead_qualified",
                "details_json": {"score": 88, "temperature": "hot"},
                "created_at": _now_iso(-47),
            },
            {
                "id": str(uuid.uuid4()),
                "lead_id": l1,
                "customer_id": c1,
                "actor_type": "ai",
                "actor_id": None,
                "action": "appointment_booked",
                "details_json": {"scheduled_at": _now_iso(24)},
                "created_at": _now_iso(-2),
            },
        ]

        self.follow_ups: list[dict[str, Any]] = [
            {
                "id": "55555555-5555-5555-5555-555555555501",
                "lead_id": l3,
                "customer_id": c3,
                "channel": "email",
                "subject": "Quick follow-up on your AI Clinic Chatbot project",
                "message_body": "Hi Karan,\n\nThanks for reaching out about an AI chatbot for MediQuick! To share a tailored estimate and architecture plan, could you let us know your target launch window and whether you need appointment booking integration?\n\nBest,\nDevLead AI Sales Team",
                "status": "draft",
                "scheduled_for": None,
                "sent_at": None,
                "created_by": None,
                "created_at": _now_iso(-6),
                "updated_at": _now_iso(-6),
            }
        ]

        self.lead_notes: list[dict[str, Any]] = [
            {
                "id": str(uuid.uuid4()),
                "lead_id": l1,
                "staff_id": "00000000-0000-0000-0000-000000000099",
                "author_name": "Demo Sales Lead",
                "content": "Client prefers Razorpay UPI + Shopify-style catalog.",
                "created_at": _now_iso(-24),
            }
        ]

        self.company_settings: dict[str, Any] = {
            "id": "default",
            "company_name": "DevLead Studio",
            "tagline": "Custom Web, Mobile & AI Software Engineering",
            "working_hours_start": "10:00",
            "working_hours_end": "18:00",
            "slot_duration_mins": 30,
            "hot_score_threshold": 70,
            "warm_score_threshold": 40,
            "auto_send_followups": False,
            "services_config": load_services_knowledge(),
            "updated_at": _now_iso(-48),
        }


demo_store = DemoStore()
