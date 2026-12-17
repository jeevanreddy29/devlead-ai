from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, EmailStr, Field


# --- Visitors ---
class VisitorSessionCreate(BaseModel):
    visitor_token: str | None = None
    user_agent: str | None = None


class VisitorResponse(BaseModel):
    id: str
    visitor_token: str
    linked_customer_id: str | None = None
    consent_given: bool = False
    first_seen_at: datetime
    last_seen_at: datetime


# --- Customers ---
class CustomerCreate(BaseModel):
    full_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    company_name: str | None = None
    source: str = "web_chat"


class CustomerUpdate(BaseModel):
    full_name: str | None = None
    email: EmailStr | None = None
    phone: str | None = None
    company_name: str | None = None


class CustomerResponse(BaseModel):
    id: str
    full_name: str | None = None
    email: str | None = None
    phone: str | None = None
    company_name: str | None = None
    source: str
    created_at: datetime
    updated_at: datetime


# --- Leads ---
LeadTemperature = Literal["hot", "warm", "cold"]
LeadStatus = Literal["new", "qualifying", "qualified", "proposal_sent", "won", "lost"]
WorkflowStage = Literal[
    "lead_created",
    "lead_qualified",
    "followup_drafted",
    "followup_approved",
    "consultation_scheduled",
    "proposal_generated",
    "deal_won",
    "deal_lost",
]


class LeadCreate(BaseModel):
    customer_id: str | None = None
    visitor_id: str | None = None
    service_type: str = "unknown"
    budget_inr: float | None = Field(default=None, ge=0)
    budget_text: str | None = None
    timeline: str | None = None
    requirements_json: dict[str, Any] = Field(default_factory=dict)
    lead_score: int = Field(default=0, ge=0, le=100)
    temperature: LeadTemperature = "cold"
    score_reason: str | None = None
    status: LeadStatus = "new"
    workflow_stage: WorkflowStage = "lead_created"


class LeadUpdate(BaseModel):
    customer_id: str | None = None
    service_type: str | None = None
    budget_inr: float | None = Field(default=None, ge=0)
    budget_text: str | None = None
    timeline: str | None = None
    requirements_json: dict[str, Any] | None = None
    lead_score: int | None = Field(default=None, ge=0, le=100)
    temperature: LeadTemperature | None = None
    score_reason: str | None = None
    status: LeadStatus | None = None
    workflow_stage: WorkflowStage | None = None
    assigned_staff_id: str | None = None


class LeadResponse(BaseModel):
    id: str
    customer_id: str | None = None
    visitor_id: str | None = None
    service_type: str
    budget_inr: float | None = None
    budget_text: str | None = None
    timeline: str | None = None
    requirements_json: dict[str, Any]
    lead_score: int
    temperature: LeadTemperature
    score_reason: str | None = None
    status: LeadStatus
    workflow_stage: WorkflowStage = "lead_created"
    assigned_staff_id: str | None = None
    created_at: datetime
    updated_at: datetime
