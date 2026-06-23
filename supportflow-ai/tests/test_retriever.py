from src.agents.policy_agent import PolicyRetrievalAgent
from src.agents.triage_agent import TriageAgent
from src.retrieval import KnowledgeRetriever


def test_retriever_returns_relevant_policy_context():
    chunks = KnowledgeRetriever().search("charged twice duplicate payment", top_k=2)

    assert chunks
    assert chunks[0].section == "Duplicate Charge Policy"
    assert chunks[0].score > 0


def test_delivery_policy_agent_filters_unrelated_sections():
    ticket = "My package has not arrived and tracking is late."
    triage = TriageAgent().analyze(ticket)

    result = PolicyRetrievalAgent().retrieve(ticket, triage)

    assert result.source_sections == ["Shipping Delay Policy"]
    assert "Password Reset Policy" not in result.source_sections
    assert "Duplicate Charge Policy" not in result.source_sections


def test_irrelevant_query_returns_no_policy():
    assert KnowledgeRetriever().search("zzzxqv unknown phrase") == []
