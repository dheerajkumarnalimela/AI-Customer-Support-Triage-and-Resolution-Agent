"""Streamlit interface for the SupportFlow multi-agent workflow."""

from __future__ import annotations

import logging

import pandas as pd
import streamlit as st

from src.config import get_settings
from src.evaluation.evaluator import evaluate
from src.exceptions import SupportFlowError
from src.logging_config import configure_logging
from src.memory import TicketMemory
from src.supervisor import SupervisorAgent

configure_logging(get_settings().log_level)
logger = logging.getLogger(__name__)

EXAMPLE_TICKETS = {
    "Duplicate subscription charge": (
        "I was charged twice for my subscription and I still have not received a refund. "
        "I contacted support last week and nobody responded."
    ),
    "Delayed package": "My package has not arrived and the tracking status is late.",
    "Account takeover": "My account was hacked and I cannot log in.",
    "Cancellation request": "Please cancel my subscription before the next renewal.",
    "Refund request": "Please refund the headset I purchased last week.",
    "Password reset issue": "I forgot my password and the reset link does not work.",
    "Angry complaint": "This service is unacceptable and I want a manager to review it.",
    "Product defect": "The conference camera arrived damaged and needs replacement.",
}

st.set_page_config(page_title="SupportFlow AI", layout="wide")


def get_supervisor() -> SupervisorAgent:
    return SupervisorAgent()


st.title("SupportFlow AI")
st.caption("Multi-Agent Customer Support Triage & Resolution Platform")
st.warning(
    "Decision-support prototype using synthetic data and mocked systems. "
    "All drafts and recommended actions require human approval."
)

with st.sidebar:
    st.header("Example tickets")
    selected_example = st.selectbox("Scenario", list(EXAMPLE_TICKETS))
    st.caption("Synthetic customer IDs")
    st.code(
        "CUST-1001  duplicate billing record\n"
        "CUST-1002  order in transit\n"
        "CUST-1003  cancelled subscription\n"
        "CUST-1004  trial subscription\n"
        "CUST-1005  enterprise account"
    )
    st.info(
        "The tool gateway reads local JSON fixtures. It does not call CRM, billing, "
        "ticketing, or messaging systems."
    )

with st.form("ticket_form"):
    customer_id = st.text_input("Customer ID", value="CUST-1001")
    ticket_text = st.text_area(
        "Customer ticket", value=EXAMPLE_TICKETS[selected_example], height=150
    )
    submitted = st.form_submit_button("Analyze ticket", width="stretch")

if submitted:
    try:
        with st.spinner("Running supervised support workflow..."):
            st.session_state.result = get_supervisor().run(ticket_text, customer_id)
    except (ValueError, SupportFlowError) as exc:
        st.error(str(exc))
    except Exception:
        logger.exception("Support workflow failed")
        st.error("The workflow could not complete. Check the application logs.")

result = st.session_state.get("result")
if result and any(not hasattr(step, "component") for step in result.action_trace):
    st.session_state.pop("result")
    result = None
if result:
    st.subheader(f"Ticket analysis | {result.ticket_id}")
    st.caption("Supervisor result assembled from specialized agents and mock tool evidence.")
    category_col, urgency_col, sentiment_col, confidence_col = st.columns(4)
    category_col.metric("Category", result.triage.category.value)
    urgency_col.metric("Urgency", result.triage.urgency.value)
    sentiment_col.metric("Sentiment", result.triage.sentiment.value)
    confidence_col.metric("Confidence", f"{result.triage.confidence_score:.0%}")

    action_col, approval_col = st.columns(2)
    with action_col.container(border=True):
        st.markdown("#### Recommended action")
        st.write(result.resolution.recommended_action.value)
        st.caption(result.resolution.reason_summary)
    with approval_col.container(border=True):
        st.markdown("#### Human approval")
        st.write("Required" if result.safety_review.requires_human_approval else "Not required")
        st.caption(result.safety_review.approval_reason)

    (
        drafts_tab,
        policy_tab,
        context_tab,
        tools_tab,
        safety_tab,
        trace_tab,
        structured_tab,
    ) = st.tabs(
        [
            "Drafts",
            "Retrieved context",
            "Customer context",
            "Tool calls",
            "Safety review",
            "Agent trace",
            "Structured output",
        ]
    )
    with drafts_tab:
        st.markdown("#### Customer-facing draft")
        st.write(result.customer_response)
        st.markdown("#### Internal support note")
        st.write(result.internal_note)
        st.warning("Review and edit drafts before use in any support channel.")
    with policy_tab:
        st.caption("Only policy sections above the relevance threshold are shown.")
        for chunk in result.retrieved_policy_context.retrieved_context:
            with st.expander(f"{chunk.section} | relevance {chunk.score:.2f}"):
                st.write(chunk.content)
        if not result.retrieved_policy_context.retrieved_context:
            st.info("No policy section passed the relevance threshold.")
    with context_tab:
        st.info(
            "Mock business data returned through the adapter-based Tool Gateway. "
            "No external business system was contacted."
        )
        st.markdown("#### Mock customer profile")
        st.json(result.customer_context.profile)
        if result.customer_context.order_status:
            st.markdown("#### Mock order status")
            st.json(result.customer_context.order_status)
        if result.customer_context.billing_status:
            st.markdown("#### Mock billing and refund status")
            st.json(result.customer_context.billing_status)
        if result.customer_context.subscription_status:
            st.markdown("#### Mock subscription status")
            st.json(result.customer_context.subscription_status)
    with tools_tab:
        st.caption("Audited mock operations routed through the Tool Gateway.")
        for tool_call in result.tools_called:
            status = "Succeeded" if tool_call.success else "Failed"
            with st.expander(f"{tool_call.name} | {status}"):
                st.json(
                    {
                        "success": tool_call.success,
                        "arguments": tool_call.arguments,
                        "output": tool_call.output,
                        "error": tool_call.error,
                    }
                )
    with safety_tab:
        approval_metric, escalation_metric = st.columns(2)
        approval_metric.metric(
            "Human approval",
            "Required" if result.safety_review.requires_human_approval else "Not required",
        )
        escalation_metric.metric("Escalation team", result.resolution.escalation_team or "None")
        st.markdown("#### Risk flags")
        st.write(result.safety_review.risk_flags or ["none"])
        st.markdown("#### Blocked automatic actions")
        st.write(result.safety_review.blocked_actions)
        st.markdown("#### Approval reason")
        st.info(result.safety_review.approval_reason)
    with trace_tab:
        st.caption("Safe workflow summaries only. Private model reasoning is not displayed.")
        for step in result.action_trace:
            with st.container(border=True):
                st.markdown(f"**{step.step}. {step.component}**")
                st.write(step.action)
                st.caption(step.summary)
    with structured_tab:
        st.json(result.model_dump(mode="json"))
        if result.errors:
            with st.expander(f"Workflow errors ({len(result.errors)})"):
                st.json([error.model_dump() for error in result.errors])

st.divider()
st.subheader("Ticket History")
history = TicketMemory().recent()
if history:
    history_frame = pd.DataFrame(history).rename(
        columns={
            "ticket_id": "Ticket",
            "customer_id": "Customer",
            "category": "Category",
            "urgency": "Urgency",
            "sentiment": "Sentiment",
            "recommended_action": "Recommended action",
            "escalation_required": "Escalated",
            "confidence_score": "Confidence",
            "created_at": "Created (UTC)",
        }
    )
    history_frame["Escalated"] = history_frame["Escalated"].astype(bool)
    history_frame["Confidence"] = history_frame["Confidence"].map(lambda value: f"{value:.0%}")
    st.dataframe(history_frame, width="stretch", hide_index=True)
else:
    st.caption("No analyzed tickets yet.")

st.divider()
st.subheader("Offline Evaluation")
st.caption("Run the deterministic workflow against the bundled synthetic regression dataset.")
if st.button("Run evaluation"):
    with st.spinner("Evaluating sample tickets..."):
        report = evaluate()
    metric_columns = st.columns(4)
    metric_columns[0].metric("Tickets evaluated", report.total_tickets)
    metric_columns[1].metric("Category accuracy", f"{report.metrics['category_accuracy']:.1%}")
    metric_columns[2].metric("Urgency accuracy", f"{report.metrics['urgency_accuracy']:.1%}")
    metric_columns[3].metric("Action accuracy", f"{report.metrics['action_accuracy']:.1%}")
    st.caption(f"Evaluation timestamp: {report.evaluated_at.isoformat()}")
    if report.failed_cases.empty:
        st.success("No mismatches in the bundled regression dataset.")
    else:
        st.dataframe(report.failed_cases, width="stretch", hide_index=True)
    with st.expander("Evaluation result JSON"):
        st.json(
            {
                "evaluated_at": report.evaluated_at.isoformat(),
                "total_tickets": report.total_tickets,
                "metrics": report.metrics,
                "confusion_examples": report.confusion_examples,
                "failed_cases": report.failed_cases.to_dict(orient="records"),
            }
        )
