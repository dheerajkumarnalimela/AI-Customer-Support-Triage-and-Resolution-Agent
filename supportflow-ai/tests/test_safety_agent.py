from src.agents.safety_agent import SafetyAgent
from src.schemas import Action, Category, ResolutionDecision, Sentiment, TriageResult, Urgency


def test_safety_agent_flags_high_risk_case():
    triage = TriageResult(
        category=Category.REFUND,
        urgency=Urgency.CRITICAL,
        sentiment=Sentiment.ANGRY,
        confidence_score=0.9,
    )
    resolution = ResolutionDecision(
        recommended_action=Action.ESCALATE_BILLING,
        escalation_required=True,
        escalation_team="Billing",
        reason_summary="Risk-based routing policy",
        confidence_score=0.9,
    )

    review = SafetyAgent().review("My lawyer expects an immediate refund", triage, resolution)

    assert review.requires_human_approval is True
    assert {"refund_request", "angry_customer", "legal_threat", "critical_ticket"} <= set(
        review.risk_flags
    )
    assert "issue_refund" in review.blocked_actions
