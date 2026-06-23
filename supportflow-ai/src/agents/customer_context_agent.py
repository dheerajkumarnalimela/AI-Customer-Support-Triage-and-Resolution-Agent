"""Customer context agent using the shared tool gateway."""

from __future__ import annotations

from ..schemas import Category, CustomerContext, TriageResult
from ..tools import ToolGateway


class CustomerContextAgent:
    def collect(
        self,
        customer_id: str,
        ticket_text: str,
        triage: TriageResult,
        gateway: ToolGateway,
    ) -> CustomerContext:
        call_start = len(gateway.calls)
        profile = gateway.lookup_customer_profile(customer_id)
        order_status: dict = {}
        billing_status: dict = {}
        subscription_status: dict = {}
        normalized_ticket = ticket_text.lower()

        if triage.category in {Category.DELIVERY, Category.PRODUCT_ISSUE, Category.REFUND} or (
            "refund" in normalized_ticket
        ):
            order_status = gateway.lookup_order_status(customer_id)
        if triage.category == Category.BILLING or any(
            term in normalized_ticket for term in {"duplicate", "twice"}
        ):
            billing_status["duplicate_charge"] = gateway.check_duplicate_charge(customer_id)
        if triage.category == Category.REFUND or "refund" in normalized_ticket:
            billing_status["refund_eligibility"] = gateway.check_refund_eligibility(
                customer_id, issue_type=triage.category.value
            )
        if triage.category == Category.CANCELLATION or "subscription" in normalized_ticket:
            subscription_status = gateway.lookup_subscription_status(customer_id)

        return CustomerContext(
            customer_id=customer_id,
            profile=profile,
            order_status=order_status,
            billing_status=billing_status,
            subscription_status=subscription_status,
            tool_results=list(gateway.calls[call_start:]),
        )
