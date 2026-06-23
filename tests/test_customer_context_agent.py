from src.agents.customer_context_agent import CustomerContextAgent
from src.agents.triage_agent import TriageAgent
from src.tools import ToolGateway


def test_unknown_customer_and_missing_order_are_returned_cleanly():
    ticket = "My package has not arrived"
    context = CustomerContextAgent().collect(
        "UNKNOWN", ticket, TriageAgent().analyze(ticket), ToolGateway()
    )

    assert context.profile["success"] is True
    assert context.profile["found"] is False
    assert context.order_status["success"] is True
    assert context.order_status["found"] is False
