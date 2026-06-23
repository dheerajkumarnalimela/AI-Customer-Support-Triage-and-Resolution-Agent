import logging

from src.supervisor import SupervisorAgent


def test_workflow_logs_safe_events_without_ticket_text(caplog):
    ticket_text = "My private package description should not be logged"

    with caplog.at_level(logging.INFO, logger="supportflow.workflow"):
        SupervisorAgent().run(ticket_text, "CUST-1002", persist=False)

    messages = " ".join(record.getMessage() for record in caplog.records)
    assert "ticket received" in messages
    assert "triage completed" in messages
    assert ticket_text not in messages
