"""Synthetic order-system adapter."""

from __future__ import annotations

from typing import Any

from ..utils import load_json_records


class OrderTool:
    def lookup_order_status(self, customer_id: str) -> dict[str, Any]:
        orders = [
            record
            for record in load_json_records("mock_orders.json")
            if record["customer_id"] == customer_id
        ]
        return {
            "success": True,
            "customer_id": customer_id,
            "found": bool(orders),
            "orders": orders,
        }
