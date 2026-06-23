"""Grounded customer and internal response drafting agent."""

from __future__ import annotations

import json
import logging

from openai import OpenAI, OpenAIError

from ..config import get_settings
from ..prompts import RESPONSE_PROMPT, SYSTEM_PROMPT
from ..schemas import (
    CustomerContext,
    PolicyRetrievalResult,
    ResolutionDecision,
    SafetyReview,
    TriageResult,
)
from ..utils import compact

logger = logging.getLogger(__name__)


class ResponseAgent:
    def draft(
        self,
        ticket_text: str,
        triage: TriageResult,
        policy: PolicyRetrievalResult,
        context: CustomerContext,
        resolution: ResolutionDecision,
        safety: SafetyReview,
    ) -> tuple[str, str]:
        local_draft = self._draft_locally(ticket_text, triage, policy, context, resolution, safety)
        settings = get_settings()
        if not settings.openai_api_key:
            return local_draft
        try:
            response = OpenAI(
                api_key=settings.openai_api_key, timeout=20.0
            ).chat.completions.create(
                model=settings.openai_model,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": RESPONSE_PROMPT.format(
                            ticket_text=ticket_text,
                            triage=triage.model_dump_json(),
                            resolution=resolution.model_dump_json(),
                            safety_review=safety.model_dump_json(),
                            policy_context=policy.model_dump_json(),
                            customer_context=context.model_dump_json(),
                        ),
                    },
                ],
                temperature=0.2,
            )
            payload = json.loads(response.choices[0].message.content or "{}")
            customer_response = payload["customer_response"]
            internal_note = payload["internal_note"]
            if not isinstance(customer_response, str) or not isinstance(internal_note, str):
                raise TypeError("Draft response fields must be strings")
            return customer_response, internal_note
        except (OpenAIError, json.JSONDecodeError, KeyError, TypeError, IndexError) as exc:
            logger.warning("Model drafting failed; using deterministic response: %s", exc)
            return local_draft

    @staticmethod
    def _draft_locally(
        ticket_text: str,
        triage: TriageResult,
        policy: PolicyRetrievalResult,
        context: CustomerContext,
        resolution: ResolutionDecision,
        safety: SafetyReview,
    ) -> tuple[str, str]:
        customer_name = context.profile.get("name", "there")
        policy_names = ", ".join(policy.source_sections) or "support policy"
        context_facts = ResponseAgent._context_facts(context)
        checked_summary = " ".join(context_facts) or "We checked the available customer record."
        policy_guidance = ResponseAgent._policy_guidance(triage, context)
        next_step = ResponseAgent._next_step(resolution)

        customer_response = (
            f'Hello {customer_name}, I reviewed your report: "{compact(ticket_text, 140)}" '
            f"{checked_summary} Under the {policy_names}, {policy_guidance} {next_step} "
            "No refund, account change, or outbound action has been completed; a support agent "
            "will review this draft first."
        )

        context_note = " ".join(context_facts) or "Customer profile was the only available context."
        risk_flags = ", ".join(safety.risk_flags) or "none"
        blocked_actions = ", ".join(safety.blocked_actions) or "none"
        escalation_note = (
            f" Escalation team: {resolution.escalation_team}."
            if resolution.escalation_required
            else ""
        )
        internal_note = (
            f"Ticket summary: {compact(ticket_text, 180)} | "
            f"Triage: {triage.category.value}; urgency={triage.urgency.value}; "
            f"sentiment={triage.sentiment.value}; confidence={triage.confidence_score:.0%}. | "
            f"Context used: {context_note} | Policy used: {policy_names}. | "
            f"Decision: {resolution.recommended_action.value} because "
            f"{resolution.reason_summary}{escalation_note} | "
            f"Human approval: required ({safety.approval_reason}) "
            f"Risk flags: {risk_flags}. Blocked actions: {blocked_actions}."
        )
        return customer_response, internal_note

    @staticmethod
    def _context_facts(context: CustomerContext) -> list[str]:
        facts: list[str] = []
        orders = context.order_status.get("orders", [])
        if orders:
            order = orders[0]
            carrier = f" with {order['carrier']}" if order.get("carrier") else ""
            delay = int(order.get("delay_days", 0))
            delay_text = f" and is {delay} days delayed" if delay else ""
            readable_status = str(order["status"]).replace("_", " ")
            facts.append(
                f"Order {order['order_id']} for the {order['item']} is {readable_status}"
                f"{carrier}{delay_text}."
            )

        duplicate = context.billing_status.get("duplicate_charge", {})
        charges = duplicate.get("charges", [])
        if duplicate.get("duplicate_charge_flag") and charges:
            facts.append(
                f"Billing records show {len(charges)} settled charges of "
                f"{charges[0]['currency']} {charges[0]['amount']:.2f} in the same duplicate group."
            )

        refund = context.billing_status.get("refund_eligibility", {})
        if refund:
            eligibility = "eligible" if refund.get("eligible") else "outside the standard window"
            facts.append(f"The refund check marks the order as {eligibility} for review.")

        subscription = context.subscription_status
        if subscription:
            renewal = subscription.get("renewal_in_days")
            renewal_text = f" and renews in {renewal} days" if renewal is not None else ""
            facts.append(
                f"Subscription {subscription.get('subscription_id', 'record')} is "
                f"{subscription.get('status', 'unknown')} on the "
                f"{subscription.get('plan', 'unknown')} plan{renewal_text}."
            )
        return facts

    @staticmethod
    def _policy_guidance(triage: TriageResult, context: CustomerContext) -> str:
        if triage.category.value == "Delivery":
            orders = context.order_status.get("orders", [])
            delay = int(orders[0].get("delay_days", 0)) if orders else 0
            return (
                f"shipments more than three business days late require a trace or specialist "
                f"review; this shipment is {delay} days late."
                if orders
                else "an order record is required before delivery guidance can be confirmed."
            )
        if triage.category.value == "Billing":
            return "confirmed duplicate charges require Billing review before any correction."
        if triage.category.value == "Refund":
            return (
                "refunds within 30 days may be approved after order verification and human review."
            )
        if triage.category.value == "Cancellation":
            return (
                "cancellation stops future renewals but does not automatically refund "
                "the current term."
            )
        if triage.category.value == "Account Access":
            return (
                "passwords and one-time codes must never be requested, and takeover "
                "concerns require specialist review."
            )
        if triage.category.value == "Product Issue":
            return "defective items may qualify for replacement or refund after order verification."
        if triage.category.value == "Technical Support":
            return (
                "the exact error, platform, version, and prior troubleshooting should be recorded."
            )
        if triage.category.value == "Complaint":
            return (
                "the experience should be acknowledged and high-risk complaints "
                "reviewed by a person."
            )
        return (
            "the available plan and account information should be confirmed before "
            "changes are made."
        )

    @staticmethod
    def _next_step(resolution: ResolutionDecision) -> str:
        if resolution.escalation_required:
            return (
                f"The recommended next step is review by the {resolution.escalation_team} team: "
                f"{resolution.reason_summary}"
            )
        if resolution.recommended_action.value == "Ask Follow-up Question":
            return (
                "Please provide the relevant order or subscription identifier so the request "
                "can be verified."
            )
        return (
            "The recommended next step is to resolve the case with this policy guidance: "
            f"{resolution.reason_summary}"
        )
