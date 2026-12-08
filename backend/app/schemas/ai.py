from typing import Literal
from pydantic import BaseModel, Field

ServiceType = Literal[
    "ecommerce",
    "mobile_app",
    "saas",
    "ai_ml",
    "website",
    "custom_software",
    "unknown",
]


class ExtractedRequirements(BaseModel):
    """Structured software project requirements extracted from customer messages."""

    service_type: ServiceType = "unknown"
    budget_inr: float | None = Field(
        default=None,
        description="Estimated budget in INR (convert lakhs/crores to numeric INR, e.g., 1.5 lakh = 150000).",
    )
    budget_text: str | None = Field(
        default=None,
        description="Original budget phrase mentioned by the customer.",
    )
    timeline: str | None = Field(
        default=None,
        description="Target timeline or launch deadline mentioned by the customer.",
    )
    timeline_weeks: int | None = Field(
        default=None,
        description="Approximate timeline converted to weeks if determinable.",
    )
    platform_targets: list[str] = Field(
        default_factory=list,
        description="Target platforms such as Web, Android, iOS, Shopify, WhatsApp.",
    )
    key_features: list[str] = Field(
        default_factory=list,
        description="Specific features requested (e.g., payment gateway, admin panel, AI chatbot).",
    )
    contact_name: str | None = None
    contact_email: str | None = None
    contact_phone: str | None = None
    company_name: str | None = None
    missing_info: list[str] = Field(
        default_factory=list,
        description="Key qualification details still missing (e.g., budget, timeline, platform).",
    )
    confidence: float = Field(default=0.7, ge=0.0, le=1.0)


class QualificationResult(BaseModel):
    """Lead score, temperature classification, and human-readable rationale."""

    score: int = Field(ge=0, le=100)
    temperature: Literal["hot", "warm", "cold"]
    reasons: list[str] = Field(default_factory=list)
    score_reason: str
    next_best_action: Literal[
        "offer_consultation",
        "ask_budget",
        "ask_requirements",
        "ask_contact",
        "nurture_followup",
    ]
