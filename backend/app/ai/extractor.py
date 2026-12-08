import re
from google import genai
from google.genai import types

from app.core.config import get_settings
from app.schemas.ai import ExtractedRequirements, ServiceType


def _heuristic_extract(conversation_text: str) -> ExtractedRequirements:
    """Deterministic fallback extractor when GEMINI_API_KEY is not configured."""
    text = conversation_text.lower()

    service_type: ServiceType = "unknown"
    if any(k in text for k in ["e-commerce", "ecommerce", "online store", "clothing", "shop", "cart"]):
        service_type = "ecommerce"
    elif any(k in text for k in ["android", "ios", "mobile app", "flutter", "react native"]):
        service_type = "mobile_app"
    elif any(k in text for k in ["ai", "chatbot", "llm", "rag", "agent", "bot"]):
        service_type = "ai_ml"
    elif any(k in text for k in ["saas", "subscription", "multi-tenant", "crm", "platform"]):
        service_type = "saas"
    elif any(k in text for k in ["custom software", "erp", "inventory", "enterprise"]):
        service_type = "custom_software"
    elif any(k in text for k in ["website", "landing page", "company site"]):
        service_type = "website"

    budget_inr: float | None = None
    budget_text: str | None = None

    lakh_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lakhs|lac|lacs)\b", text)
    if lakh_match:
        val = float(lakh_match.group(1))
        budget_inr = val * 100_000
        budget_text = f"₹{lakh_match.group(1)} lakh"
    else:
        rupee_match = re.search(r"(?:₹|rs\.?|inr)\s*([\d,]+)", text)
        if rupee_match:
            raw_num = rupee_match.group(1).replace(",", "")
            if raw_num.isdigit():
                budget_inr = float(raw_num)
                budget_text = f"₹{rupee_match.group(1)}"

    timeline: str | None = None
    timeline_weeks: int | None = None
    weeks_match = re.search(r"(\d+)\s*weeks?", text)
    months_match = re.search(r"(\d+)\s*months?", text)
    if weeks_match:
        timeline_weeks = int(weeks_match.group(1))
        timeline = f"{timeline_weeks} weeks"
    elif months_match:
        months = int(months_match.group(1))
        timeline_weeks = months * 4
        timeline = f"{months} months"

    platforms: list[str] = []
    for label, kw in [("Web", "web"), ("Android", "android"), ("iOS", "ios")]:
        if kw in text:
            platforms.append(label)

    features: list[str] = []
    feature_keywords = [
        "payment gateway",
        "product management",
        "customer login",
        "admin dashboard",
        "push notifications",
        "whatsapp",
        "analytics",
        "inventory",
    ]
    for feat in feature_keywords:
        if feat in text:
            features.append(feat.title())

    email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", conversation_text)
    phone_match = re.search(r"(?:\+91[\s-]?)?[6-9]\d{9}\b", conversation_text)

    missing: list[str] = []
    if budget_inr is None:
        missing.append("budget")
    if timeline is None:
        missing.append("timeline")
    if service_type == "unknown":
        missing.append("service_type")
    if not email_match and not phone_match:
        missing.append("contact_info")

    return ExtractedRequirements(
        service_type=service_type,
        budget_inr=budget_inr,
        budget_text=budget_text,
        timeline=timeline,
        timeline_weeks=timeline_weeks,
        platform_targets=platforms,
        key_features=features,
        contact_email=email_match.group(0) if email_match else None,
        contact_phone=phone_match.group(0) if phone_match else None,
        missing_info=missing,
        confidence=0.75 if service_type != "unknown" else 0.45,
    )


def extract_requirements(conversation_text: str) -> ExtractedRequirements:
    """Extract structured project requirements using Gemini Structured Outputs."""
    settings = get_settings()
    if not settings.has_gemini:
        return _heuristic_extract(conversation_text)

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = (
        "You are an AI sales analyst for a software development company.\n"
        "Extract structured software project requirements from the conversation below.\n"
        "Convert Indian currency expressions like '1.5 lakh' to 150000 INR.\n"
        "Only include facts explicitly stated or strongly implied by the customer.\n\n"
        f"Conversation:\n{conversation_text}"
    )

    try:
        response = client.models.generate_content(
            model=settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=ExtractedRequirements,
                temperature=0.1,
            ),
        )
        if response.parsed is not None:
            return response.parsed
        if response.text:
            return ExtractedRequirements.model_validate_json(response.text)
    except Exception:
        # Graceful fallback so chat never crashes on transient API errors
        return _heuristic_extract(conversation_text)

    return _heuristic_extract(conversation_text)
