"""Adapter-based gateway for all business-system tool calls."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..exceptions import ToolExecutionError
from ..schemas import Category, Sentiment, ToolResult, Urgency
from .billing_tool import BillingTool
from .crm_tool import CRMTool
from .order_tool import OrderTool
from .refund_tool import RefundTool
from .subscription_tool import SubscriptionTool
from .ticketing_tool import TicketingTool

ToolCallable = Callable[..., dict[str, Any]]


class ToolGateway:
    """Route tool calls to replaceable adapters and retain an audit record."""

    def __init__(
        self,
        crm: CRMTool | None = None,
        orders: OrderTool | None = None,
        billing: BillingTool | None = None,
        refunds: RefundTool | None = None,
        subscriptions: SubscriptionTool | None = None,
        ticketing: TicketingTool | None = None,
    ) -> None:
        self.crm = crm or CRMTool()
        self.orders = orders or OrderTool()
        self.billing = billing or BillingTool()
        self.refunds = refunds or RefundTool()
        self.subscriptions = subscriptions or SubscriptionTool()
        self.ticketing = ticketing or TicketingTool()
        self.calls: list[ToolResult] = []

    def _invoke(self, name: str, function: ToolCallable, **arguments: Any) -> dict[str, Any]:
        try:
            output = function(**arguments)
            output.setdefault("success", True)
            self.calls.append(
                ToolResult(name=name, arguments=arguments, success=True, output=output)
            )
            return output
        except (OSError, ValueError, KeyError, TypeError) as exc:
            message = f"{name} failed: {type(exc).__name__}"
            self.calls.append(
                ToolResult(
                    name=name,
                    arguments=arguments,
                    success=False,
                    output={},
                    error=message,
                )
            )
            raise ToolExecutionError(message) from exc

    def lookup_customer_profile(self, customer_id: str) -> dict[str, Any]:
        return self._invoke(
            "lookup_customer_profile", self.crm.lookup_customer_profile, customer_id=customer_id
        )

    def lookup_order_status(self, customer_id: str) -> dict[str, Any]:
        return self._invoke(
            "lookup_order_status", self.orders.lookup_order_status, customer_id=customer_id
        )

    def check_refund_eligibility(self, customer_id: str, issue_type: str) -> dict[str, Any]:
        return self._invoke(
            "check_refund_eligibility",
            self.refunds.check_refund_eligibility,
            customer_id=customer_id,
            issue_type=issue_type,
        )

    def check_duplicate_charge(self, customer_id: str) -> dict[str, Any]:
        return self._invoke(
            "check_duplicate_charge",
            self.billing.check_duplicate_charge,
            customer_id=customer_id,
        )

    def lookup_subscription_status(self, customer_id: str) -> dict[str, Any]:
        return self._invoke(
            "lookup_subscription_status",
            self.subscriptions.lookup_subscription_status,
            customer_id=customer_id,
        )

    def create_internal_ticket(self, summary: str, priority: str, team: str) -> dict[str, Any]:
        return self._invoke(
            "create_internal_ticket",
            self.ticketing.create_internal_ticket,
            summary=summary,
            priority=priority,
            team=team,
        )

    def recommend_escalation(
        self, category: Category, urgency: Urgency, sentiment: Sentiment
    ) -> dict[str, Any]:
        def recommendation(**_: Any) -> dict[str, Any]:
            required = urgency == Urgency.CRITICAL or (
                urgency == Urgency.HIGH and sentiment in {Sentiment.FRUSTRATED, Sentiment.ANGRY}
            )
            team_by_category = {
                Category.BILLING: "Billing",
                Category.REFUND: "Billing",
                Category.TECHNICAL_SUPPORT: "Technical",
                Category.DELIVERY: "Shipping",
                Category.ACCOUNT_ACCESS: "Account",
            }
            return {
                "success": True,
                "escalation_required": required,
                "team": team_by_category.get(category, "General Support") if required else None,
                "reason": "Risk-based routing policy"
                if required
                else "No mandatory escalation signal",
            }

        return self._invoke(
            "recommend_escalation",
            recommendation,
            category=category.value,
            urgency=urgency.value,
            sentiment=sentiment.value,
        )
