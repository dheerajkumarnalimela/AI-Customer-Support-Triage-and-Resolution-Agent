import pytest

from src.exceptions import RetrievalError
from src.memory import TicketMemory
from src.schemas import Action, AgentFinalResult
from src.supervisor import SupervisorAgent


def test_supervisor_returns_structured_result(tmp_path):
    memory = TicketMemory(tmp_path / "supportflow.db")
    result = SupervisorAgent(memory=memory).run(
        "My package has not arrived and tracking is late", "CUST-1002"
    )

    assert isinstance(result, AgentFinalResult)
    assert result.retrieved_policy_context.retrieved_context
    assert any(call.name == "lookup_order_status" for call in result.tools_called)
    assert result.action_trace[-1].component == "Memory Layer"
    assert memory.get(result.ticket_id) is not None


def test_unknown_customer_requests_follow_up():
    result = SupervisorAgent().run(
        "What subscription plans are available?", "UNKNOWN", persist=False
    )

    assert result.resolution.recommended_action == Action.FOLLOW_UP


def test_high_risk_billing_routes_to_billing():
    result = SupervisorAgent().run(
        "I am furious that I was charged twice; fix this urgently", "CUST-1001", persist=False
    )

    assert result.resolution.recommended_action == Action.ESCALATE_BILLING
    assert result.resolution.escalation_required is True
    assert any(call.name == "create_internal_ticket" for call in result.tools_called)


def test_mixed_billing_ticket_calls_all_relevant_tools():
    result = SupervisorAgent().run(
        "I was charged twice for my subscription and have not received a refund.",
        "CUST-1001",
        persist=False,
    )
    tool_names = {call.name for call in result.tools_called}

    assert {
        "check_duplicate_charge",
        "check_refund_eligibility",
        "lookup_subscription_status",
    } <= tool_names
    assert result.resolution.recommended_action == Action.ESCALATE_BILLING


def test_non_persistent_run_does_not_create_database(tmp_path, monkeypatch):
    database_path = tmp_path / "unused.db"
    monkeypatch.setenv("SUPPORTFLOW_DB_PATH", str(database_path))

    SupervisorAgent().run("Where is my package?", "CUST-1002", persist=False)

    assert not database_path.exists()


def test_response_falls_back_without_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    result = SupervisorAgent().run("Please cancel my subscription", "CUST-1003", persist=False)

    assert result.customer_response.startswith("Hello Sam Okafor")
    assert "Human approval: required" in result.internal_note


def test_delayed_delivery_is_specific_and_escalates_to_shipping():
    result = SupervisorAgent().run(
        "My package has not arrived and tracking is late.", "CUST-1002", persist=False
    )

    assert result.resolution.recommended_action == Action.ESCALATE_SHIPPING
    assert "ORD-502" in result.customer_response
    assert "5 days delayed" in result.customer_response
    assert "Shipping" in result.customer_response
    assert "Shipping Delay Policy" in result.internal_note


def test_delivery_without_order_requests_follow_up():
    result = SupervisorAgent().run("My package has not arrived.", "UNKNOWN", persist=False)

    assert result.resolution.recommended_action == Action.FOLLOW_UP


def test_action_trace_names_each_workflow_stage():
    result = SupervisorAgent().run(
        "My package has not arrived and tracking is late.", "CUST-1002", persist=False
    )
    agents = [step.component for step in result.action_trace]

    assert agents == [
        "Supervisor Agent",
        "Triage Agent",
        "Policy Retrieval Agent",
        "Customer Context Agent",
        "Resolution Agent",
        "Safety / Human Approval Agent",
        "Response Agent",
    ]


def test_empty_ticket_is_rejected():
    with pytest.raises(ValueError, match="Ticket text cannot be empty"):
        SupervisorAgent().run("  ", "CUST-1001", persist=False)


def test_retrieval_failure_is_reported_and_recoverable():
    class FailingPolicyAgent:
        def retrieve(self, ticket_text, triage):
            raise RetrievalError("Policy index unavailable")

    result = SupervisorAgent(policy_agent=FailingPolicyAgent()).run(
        "Where is my package?", "CUST-1002", persist=False
    )

    assert result.resolution.recommended_action == Action.FOLLOW_UP
    assert result.errors[0].component == "Policy Retrieval Agent"
    assert result.errors[0].recoverable is True
