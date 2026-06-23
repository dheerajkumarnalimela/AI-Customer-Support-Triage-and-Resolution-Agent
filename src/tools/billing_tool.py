"""Synthetic billing-system adapter."""

from __future__ import annotations

from typing import Any

from ..utils import load_json_records


class BillingTool:
    def check_duplicate_charge(self, customer_id: str) -> dict[str, Any]:
        records = [
            record
            for record in load_json_records("mock_billing.json")
            if record["customer_id"] == customer_id
        ]
        duplicates = [record for record in records if record.get("duplicate_group")]
        return {
            "success": True,
            "customer_id": customer_id,
            "found": bool(records),
            "duplicate_charge_flag": bool(duplicates),
            "charges": records,
            "requires_billing_review": bool(duplicates),
        }
