import pytest

from src.exceptions import ToolExecutionError
from src.tools import ToolGateway
from src.tools.crm_tool import CRMTool


def test_gateway_returns_mock_business_data():
    gateway = ToolGateway()

    profile = gateway.lookup_customer_profile("CUST-1001")
    orders = gateway.lookup_order_status("CUST-1002")
    billing = gateway.check_duplicate_charge("CUST-1001")
    subscription = gateway.lookup_subscription_status("CUST-1003")

    assert profile["name"] == "Avery Chen"
    assert profile["success"] is True
    assert orders["orders"][0]["status"] == "in_transit"
    assert billing["duplicate_charge_flag"] is True
    assert subscription["status"] == "cancelled"
    assert all(call.success for call in gateway.calls)
    assert len(gateway.calls) == 4


def test_ticketing_adapter_only_creates_draft():
    result = ToolGateway().create_internal_ticket("Review charge", "High", "Billing")

    assert result["status"] == "draft_for_human_approval"
    assert result["internal_ticket_id"].startswith("DRAFT-")


def test_refund_eligibility_uses_relative_order_age():
    gateway = ToolGateway()

    recent_order = gateway.check_refund_eligibility("CUST-1001", "product return")
    old_order = gateway.check_refund_eligibility("CUST-1003", "product return")

    assert recent_order["eligible"] is True
    assert recent_order["orders"][0]["age_days"] == 11
    assert old_order["eligible"] is False
    assert old_order["orders"][0]["age_days"] == 51


def test_gateway_records_adapter_failure():
    class FailingCRM(CRMTool):
        def lookup_customer_profile(self, customer_id: str):
            raise ValueError("malformed fixture")

    gateway = ToolGateway(crm=FailingCRM())

    with pytest.raises(ToolExecutionError):
        gateway.lookup_customer_profile("CUST-1001")

    assert gateway.calls[0].success is False
    assert gateway.calls[0].error == "lookup_customer_profile failed: ValueError"
