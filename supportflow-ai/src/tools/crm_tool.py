"""Synthetic CRM adapter."""

from __future__ import annotations

from typing import Any

from ..utils import load_json_records


class CRMTool:
    def lookup_customer_profile(self, customer_id: str) -> dict[str, Any]:
        customer = next(
            (
                record
                for record in load_json_records("mock_customers.json")
                if record["customer_id"] == customer_id
            ),
            None,
        )
        if customer:
            return {"success": True, "found": True, **customer}
        return {
            "success": True,
            "customer_id": customer_id,
            "found": False,
            "message": "Customer not found",
        }
