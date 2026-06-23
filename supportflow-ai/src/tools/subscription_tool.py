"""Synthetic subscription-system adapter."""

from __future__ import annotations

from typing import Any

from ..utils import load_json_records


class SubscriptionTool:
    def lookup_subscription_status(self, customer_id: str) -> dict[str, Any]:
        subscription = next(
            (
                record
                for record in load_json_records("mock_subscriptions.json")
                if record["customer_id"] == customer_id
            ),
            None,
        )
        if subscription:
            return {"success": True, "found": True, **subscription}
        return {
            "success": True,
            "customer_id": customer_id,
            "found": False,
            "status": "unknown",
        }
