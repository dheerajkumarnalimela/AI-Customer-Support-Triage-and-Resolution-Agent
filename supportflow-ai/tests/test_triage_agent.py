from src.agents.triage_agent import TriageAgent
from src.schemas import Category, Sentiment, TriageResult, Urgency


def test_triage_output_shape():
    result = TriageAgent().analyze("I was charged twice and I am furious")

    assert isinstance(result, TriageResult)
    assert result.category == Category.BILLING
    assert result.urgency == Urgency.HIGH
    assert result.sentiment == Sentiment.ANGRY
    assert 0 <= result.confidence_score <= 1


def test_account_takeover_is_critical():
    result = TriageAgent().analyze("My account was hacked and I cannot log in")

    assert result.category == Category.ACCOUNT_ACCESS
    assert result.urgency == Urgency.CRITICAL
