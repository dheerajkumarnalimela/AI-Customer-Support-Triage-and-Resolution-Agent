"""Validated data contracts for the SupportFlow workflow."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Category(str, Enum):
    BILLING = "Billing"
    REFUND = "Refund"
    DELIVERY = "Delivery"
    ACCOUNT_ACCESS = "Account Access"
    CANCELLATION = "Cancellation"
    PRODUCT_ISSUE = "Product Issue"
    TECHNICAL_SUPPORT = "Technical Support"
    COMPLAINT = "Complaint"
    GENERAL_QUESTION = "General Question"


class Urgency(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class Sentiment(str, Enum):
    POSITIVE = "Positive"
    NEUTRAL = "Neutral"
    FRUSTRATED = "Frustrated"
    ANGRY = "Angry"
    CONFUSED = "Confused"


class Action(str, Enum):
    RESOLVE = "Resolve"
    FOLLOW_UP = "Ask Follow-up Question"
    ESCALATE_HUMAN = "Escalate to Human"
    ESCALATE_BILLING = "Escalate to Billing Team"
    ESCALATE_TECHNICAL = "Escalate to Technical Team"
    ESCALATE_SHIPPING = "Escalate to Shipping Team"
    ESCALATE_ACCOUNT = "Escalate to Account Team"


class TriageResult(BaseModel):
    category: Category
    urgency: Urgency
    sentiment: Sentiment
    confidence_score: float = Field(ge=0, le=1)


class RetrievedPolicyChunk(BaseModel):
    section: str
    content: str
    score: float = Field(ge=0)


class PolicyRetrievalResult(BaseModel):
    query: str
    retrieved_context: list[RetrievedPolicyChunk]
    source_sections: list[str]


class ToolResult(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    success: bool = True
    output: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None


class CustomerContext(BaseModel):
    customer_id: str
    profile: dict[str, Any] = Field(default_factory=dict)
    order_status: dict[str, Any] = Field(default_factory=dict)
    billing_status: dict[str, Any] = Field(default_factory=dict)
    subscription_status: dict[str, Any] = Field(default_factory=dict)
    tool_results: list[ToolResult] = Field(default_factory=list)


class ResolutionDecision(BaseModel):
    recommended_action: Action
    escalation_required: bool
    escalation_team: str | None = None
    reason_summary: str
    confidence_score: float = Field(ge=0, le=1)


class SafetyReview(BaseModel):
    requires_human_approval: bool
    risk_flags: list[str] = Field(default_factory=list)
    blocked_actions: list[str] = Field(default_factory=list)
    approval_reason: str


class ActionTraceStep(BaseModel):
    step: int = Field(ge=1)
    component: str
    action: str
    summary: str


class WorkflowError(BaseModel):
    component: str
    error_type: str
    message: str
    recoverable: bool


class AgentFinalResult(BaseModel):
    ticket_id: str
    customer_id: str
    original_ticket: str
    triage: TriageResult
    retrieved_policy_context: PolicyRetrievalResult
    customer_context: CustomerContext
    resolution: ResolutionDecision
    safety_review: SafetyReview
    customer_response: str
    internal_note: str
    tools_called: list[ToolResult]
    action_trace: list[ActionTraceStep]
    errors: list[WorkflowError] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
