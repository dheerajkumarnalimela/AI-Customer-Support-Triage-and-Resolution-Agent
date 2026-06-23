"""Resolution recommendation agent."""

from __future__ import annotations

from typing import Any

from ..schemas import (
    Action,
    Category,
    CustomerContext,
    PolicyRetrievalResult,
    ResolutionDecision,
    Sentiment,
    TriageResult,
)


class ResolutionAgent:
    def decide(
        self,
        ticket_text: str,
        triage: TriageResult,
        policy: PolicyRetrievalResult,
        context: CustomerContext,
        escalation: dict[str, Any],
    ) -> ResolutionDecision:
        customer_found = context.profile.get("found", True) is not False
        if not customer_found or triage.confidence_score < 0.55 or not policy.retrieved_context:
            return ResolutionDecision(
                recommended_action=Action.FOLLOW_UP,
                escalation_required=False,
                reason_summary="Additional customer or issue details are required.",
                confidence_score=max(0.4, triage.confidence_score - 0.1),
            )

        if triage.category == Category.DELIVERY:
            orders = context.order_status.get("orders", [])
            if not orders:
                return ResolutionDecision(
                    recommended_action=Action.FOLLOW_UP,
                    escalation_required=False,
                    reason_summary="No order record was available to verify the delivery status.",
                    confidence_score=max(0.5, triage.confidence_score - 0.1),
                )
            delayed_order = max(orders, key=lambda order: int(order.get("delay_days", 0)))
            delay_days = int(delayed_order.get("delay_days", 0))
            if delay_days > 3:
                return ResolutionDecision(
                    recommended_action=Action.ESCALATE_SHIPPING,
                    escalation_required=True,
                    escalation_team="Shipping",
                    reason_summary=(
                        f"Order {delayed_order['order_id']} is {delay_days} days beyond its "
                        "estimated delivery date, exceeding the policy threshold."
                    ),
                    confidence_score=triage.confidence_score,
                )
            return ResolutionDecision(
                recommended_action=Action.RESOLVE,
                escalation_required=False,
                reason_summary=(
                    f"Order {delayed_order['order_id']} is within the three-day delivery "
                    "monitoring window."
                ),
                confidence_score=triage.confidence_score,
            )

        duplicate_check = context.billing_status.get("duplicate_charge", {})
        duplicate_signal = any(term in ticket_text.lower() for term in {"duplicate", "twice"})
        if duplicate_signal and duplicate_check.get("duplicate_charge_flag"):
            return ResolutionDecision(
                recommended_action=Action.ESCALATE_BILLING,
                escalation_required=True,
                escalation_team="Billing",
                reason_summary="Mock billing records indicate a duplicate charge requiring review.",
                confidence_score=triage.confidence_score,
            )

        if escalation["escalation_required"]:
            team = escalation["team"]
            action_by_team = {
                "Billing": Action.ESCALATE_BILLING,
                "Technical": Action.ESCALATE_TECHNICAL,
                "Shipping": Action.ESCALATE_SHIPPING,
                "Account": Action.ESCALATE_ACCOUNT,
            }
            return ResolutionDecision(
                recommended_action=action_by_team.get(team, Action.ESCALATE_HUMAN),
                escalation_required=True,
                escalation_team=team,
                reason_summary=escalation["reason"],
                confidence_score=triage.confidence_score,
            )

        if triage.category == Category.COMPLAINT and triage.sentiment == Sentiment.ANGRY:
            return ResolutionDecision(
                recommended_action=Action.ESCALATE_HUMAN,
                escalation_required=True,
                escalation_team="General Support",
                reason_summary="Angry complaint requires human review.",
                confidence_score=triage.confidence_score,
            )

        return ResolutionDecision(
            recommended_action=Action.RESOLVE,
            escalation_required=False,
            reason_summary="Available policy and customer context support a drafted resolution.",
            confidence_score=triage.confidence_score,
        )
