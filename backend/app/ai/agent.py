from google import genai
from google.genai import types

from app.ai.rag import format_rag_context, retrieve_service_context
from app.core.config import get_settings
from app.schemas.ai import ExtractedRequirements, QualificationResult


def _fallback_reply(
    user_message: str,
    extracted: ExtractedRequirements,
    qualification: QualificationResult,
) -> str:
    """Helpful domain-aware fallback reply when GEMINI_API_KEY is not set."""
    service_label = extracted.service_type.replace("_", " ").title()
    parts: list[str] = []

    if extracted.service_type != "unknown":
        parts.append(
            f"Thanks for sharing! We regularly build **{service_label}** solutions."
        )
    else:
        parts.append(
            "Thanks for reaching out to DevLead Studio! We build websites, mobile apps, e-commerce platforms, SaaS products, and AI applications."
        )

    if extracted.budget_text:
        parts.append(f"I've noted your budget around **{extracted.budget_text}**.")
    if extracted.timeline:
        parts.append(f"Your target timeline of **{extracted.timeline}** looks great.")

    if qualification.next_best_action == "ask_budget":
        parts.append(
            "To recommend the right architecture and scope, do you have an approximate budget range in mind (e.g., ₹1L–₹3L or ₹3L+)?"
        )
    elif qualification.next_best_action == "ask_requirements":
        rag_services = retrieve_service_context(user_message, extracted.service_type, top_k=1)
        if rag_services and rag_services[0].get("discovery_questions"):
            q = rag_services[0]["discovery_questions"][0]
            parts.append(q)
        else:
            parts.append("Could you share the key features or platforms (Web, Android, iOS) you need?")
    elif qualification.next_best_action == "ask_contact":
        parts.append(
            "Your project looks like a strong fit! Could you share your **name and email** so our engineering lead can send a proposal or schedule a free 30-minute consultation?"
        )
    elif qualification.next_best_action == "offer_consultation":
        parts.append(
            "Your requirements are clear and well-aligned with our team! Would you like to **book a free 30-minute consultation** using the slot picker below?"
        )
    else:
        parts.append(
            "Could you share your target launch timeline or any must-have features so we can prepare an accurate estimate?"
        )

    return " ".join(parts)


def generate_sales_reply(
    history: list[dict[str, str]],
    user_message: str,
    extracted: ExtractedRequirements,
    qualification: QualificationResult,
) -> str:
    """Generate a tailored, concise sales assistant reply using Gemini + RAG."""
    settings = get_settings()
    if not settings.has_gemini:
        return _fallback_reply(user_message, extracted, qualification)

    rag_services = retrieve_service_context(user_message, extracted.service_type, top_k=2)
    rag_context = format_rag_context(rag_services)

    transcript = "\n".join(
        f"{m['sender_type'].upper()}: {m['content']}" for m in history[-8:]
    )

    system_prompt = (
        "You are DevLead AI, a friendly, sharp virtual sales assistant for a software development company.\n"
        "Your job:\n"
        "1. Understand the visitor's software project (Website, E-commerce, Android/iOS App, SaaS, AI/ML, Custom Software).\n"
        "2. Ask 1-2 relevant discovery questions at a time using the Service Knowledge below.\n"
        "3. Politely gather missing qualification info: service type, approximate budget, timeline, and contact email/phone.\n"
        "4. When the lead is Hot or ready, invite them to book a free 30-minute consultation.\n"
        "5. Never guarantee exact fixed pricing without a discovery call; quote only typical ranges.\n"
        "6. Keep replies concise (2-4 sentences).\n\n"
        f"Service Knowledge (RAG):\n{rag_context}\n\n"
        f"Current Extracted Requirements: {extracted.model_dump_json()}\n"
        f"Current Qualification: score={qualification.score}/100 ({qualification.temperature}), "
        f"next_best_action={qualification.next_best_action}\n"
    )

    client = genai.Client(api_key=settings.gemini_api_key)
    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=f"Recent conversation:\n{transcript}\n\nLatest visitor message: {user_message}",
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.4,
            ),
        )
        if response.text:
            return response.text.strip()
    except Exception:
        return _fallback_reply(user_message, extracted, qualification)

    return _fallback_reply(user_message, extracted, qualification)
