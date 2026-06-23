"""Synthetic refund-policy adapter."""

from __future__ import annotations

from typing import Any

from ..utils import load_json_records


class RefundTool:
    def check_refund_eligibility(self, customer_id: str, issue_type: str) -> dict[str, Any]:
        orders = [
            record
            for record in load_json_records("mock_orders.json")
            if record["customer_id"] == customer_id
        ]
        assessments = []
        for order in orders:
            age_days = int(order["purchase_age_days"])
            eligible = 0 <= age_days <= 30 and order["status"] not in {"refunded", "cancelled"}
            assessments.append(
                {"order_id": order["order_id"], "eligible": eligible, "age_days": age_days}
            )
        return {
            "success": True,
            "customer_id": customer_id,
            "issue_type": issue_type,
            "eligible": any(item["eligible"] for item in assessments),
            "orders": assessments,
            "requires_human_approval": True,
        }
