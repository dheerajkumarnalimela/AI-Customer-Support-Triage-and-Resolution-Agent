import pytest
from pydantic import ValidationError

from src.schemas import Action, Category, ResolutionDecision, Sentiment, TriageResult, Urgency


def test_triage_confidence_must_be_bounded():
    with pytest.raises(ValidationError):
        TriageResult(
            category=Category.DELIVERY,
            urgency=Urgency.LOW,
            sentiment=Sentiment.NEUTRAL,
            confidence_score=1.1,
        )


def test_resolution_action_is_validated():
    with pytest.raises(ValidationError):
        ResolutionDecision(
            recommended_action="Send Refund",
            escalation_required=False,
            reason_summary="Unsupported action",
            confidence_score=0.5,
        )


def test_allowed_resolution_action_is_accepted():
    decision = ResolutionDecision(
        recommended_action=Action.ESCALATE_HUMAN,
        escalation_required=True,
        escalation_team="General Support",
        reason_summary="Human review required",
        confidence_score=0.8,
    )

    assert decision.recommended_action == Action.ESCALATE_HUMAN
