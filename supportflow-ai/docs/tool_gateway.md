# Tool Gateway

## Adapter design

`ToolGateway` is the only business-operation interface used by agents. It accepts injectable adapters for CRM, orders, billing, refunds, subscriptions, and ticketing. This isolates fixture and transport details from orchestration.

## Mock systems

| Adapter | Source | Operation |
|---|---|---|
| `CRMTool` | `mock_customers.json` | Profile lookup |
| `OrderTool` | `mock_orders.json` | Order and delay status |
| `BillingTool` | `mock_billing.json` | Duplicate charge evidence |
| `RefundTool` | Mock orders, 30-day rule | Eligibility assessment |
| `SubscriptionTool` | `mock_subscriptions.json` | Plan and renewal status |
| `TicketingTool` | Local draft | Approval-gated ticket draft |

## Response contract

Every adapter returns a JSON-serializable dictionary containing `success`. Lookup responses also use `found`. Missing records are not transport failures: they return `success: true` and `found: false` so the Resolution Agent can ask for more information.

The gateway wraps each call in `ToolResult`:

```json
{
  "name": "lookup_order_status",
  "arguments": {"customer_id": "CUST-1002"},
  "success": true,
  "output": {"success": true, "found": true, "orders": []},
  "error": null
}
```

Adapter exceptions produce `success: false`, a safe error summary, and `ToolExecutionError`. Arguments and outputs remain available in the final result for local debugging, but structured logs do not include them.

## External integration path

No MCP implementation exists in this version. A future MCP or enterprise adapter should map gateway arguments to approved tool schemas, validate responses, enforce timeouts and authentication, redact sensitive values, and preserve `ToolResult` auditing.

Read-only operations should be integrated first. Sensitive writes require separate authorization, idempotency, and human approval.

