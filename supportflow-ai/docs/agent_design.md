# Agent Design

## Supervisor orchestration

The Supervisor validates input, creates a ticket ID, initializes safe observability, and invokes agents in dependency order. It owns the action trace, error collection, final Pydantic assembly, and optional persistence.

The Supervisor does not classify, retrieve policy, inspect fixture files, apply safety policy, or draft text directly.

## Agent contracts

| Component | Input | Output | Responsibility |
|---|---|---|---|
| Triage Agent | Ticket text | `TriageResult` | Category, urgency, sentiment, confidence |
| Policy Retrieval Agent | Ticket, triage | `PolicyRetrievalResult` | Relevant policy chunks and sources |
| Customer Context Agent | Customer, ticket, triage, gateway | `CustomerContext` | Applicable business lookups |
| Resolution Agent | Ticket, triage, policy, context, escalation signal | `ResolutionDecision` | One allowed next action |
| Safety Agent | Ticket, triage, resolution | `SafetyReview` | Risk, blocked actions, approval requirement |
| Response Agent | Complete case state | Two draft strings | Grounded customer and internal drafts |

## Action trace

Each `ActionTraceStep` contains a one-based step number, component name, performed action, and short result summary. The trace is operational metadata, not chain-of-thought. It contains category labels, policy names, called tool names, routing outcomes, and save status without free-form deliberation.

## Structured outputs

Enumerations constrain categories, urgency, sentiment, and actions. Confidence scores are bounded between zero and one. Tool results include success status and optional errors. `WorkflowError` identifies component, type, safe message, and recoverability.

## Failure behavior

- Empty input fails validation before orchestration.
- Triage failure stops the workflow because downstream routing would be unsafe.
- Retrieval failure produces empty context, a recoverable error, and follow-up routing.
- Tool failure creates a failed `ToolResult`; customer context falls back to unavailable.
- Optional model failure uses deterministic drafting.
- Memory failure leaves the response available but records that history was not saved.

## Human approval

All outbound drafts require review. Additional flags cover refunds, account access, financial disputes, legal threats, anger, critical urgency, and specialist routing. No component has an implementation capable of sending a message or changing a customer system.

