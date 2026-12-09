from pydantic import BaseModel

from app.ai.agent import generate_sales_reply
from app.ai.extractor import extract_requirements
from app.ai.qualifier import qualify_lead
from app.ai.rag import retrieve_service_context
from app.schemas.ai import ExtractedRequirements, QualificationResult


class OrchestratorOutput(BaseModel):
    """Typed output contract produced by the 4-stage SalesWorkflowOrchestrator."""

    extracted: ExtractedRequirements
    qualification: QualificationResult
    reply: str
    offer_booking: bool
    suggested_slots: list[dict[str, str]] = []
    matched_services: list[str]
    stages_executed: list[str]


class SalesWorkflowOrchestrator:
    """Coordinates Lead Understanding, Qualification, Communication, and Appointment scheduling."""

    def run(
        self,
        history: list[dict[str, str]],
        latest_message: str,
        hot_threshold: int = 70,
        warm_threshold: int = 40,
        known_name: str | None = None,
        known_email: str | None = None,
        known_phone: str | None = None,
        available_slots: list[dict[str, str]] | None = None,
    ) -> OrchestratorOutput:
        stages: list[str] = []

        # 1. Lead Understanding Agent (Extraction + Service Knowledge RAG)
        full_visitor_text = "\n".join(
            m["content"] for m in history if m.get("sender_type") == "visitor"
        )
        extracted = extract_requirements(full_visitor_text or latest_message)
        if known_name and not extracted.contact_name:
            extracted.contact_name = known_name
        if known_email and not extracted.contact_email:
            extracted.contact_email = known_email
        if known_phone and not extracted.contact_phone:
            extracted.contact_phone = known_phone
        rag_services = retrieve_service_context(latest_message, extracted.service_type, top_k=2)
        stages.append("lead_understanding")

        # 2. Qualification Agent (Transparent Business-Rule Scoring)
        qualification = qualify_lead(
            extracted,
            hot_threshold=hot_threshold,
            warm_threshold=warm_threshold,
        )
        stages.append("qualification")

        # 3. Communication Agent (Gemini + RAG Response Generation)
        reply = generate_sales_reply(history, latest_message, extracted, qualification)
        stages.append("communication")

        # 4. Appointment Agent (Consultation Readiness & Slot Selection)
        offer_booking = (
            qualification.next_best_action == "offer_consultation"
            or qualification.score >= hot_threshold
        )
        suggested_slots = (available_slots or [])[:4] if offer_booking else []
        stages.append("appointment_agent")

        return OrchestratorOutput(
            extracted=extracted,
            qualification=qualification,
            reply=reply,
            offer_booking=offer_booking,
            suggested_slots=suggested_slots,
            matched_services=[s["service_type"] for s in rag_services],
            stages_executed=stages,
        )


orchestrator = SalesWorkflowOrchestrator()
