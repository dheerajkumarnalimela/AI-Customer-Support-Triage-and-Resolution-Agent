# SupportFlow AI

## Project Overview

SupportFlow AI is a multi-agent decision-support platform for customer support triage and resolution using retrieval-augmented generation, tool calling, structured outputs, local memory, evaluation, and human approval.

The reference implementation uses synthetic customer data and local mock business systems. It produces recommendations and response drafts but never sends messages, issues refunds, changes accounts, or performs other customer actions. An authorized support agent must review every draft.

## Problem Statement

Support cases often require several distinct operations: classify the request, assess risk, find policy, inspect customer records, select a resolution path, and prepare internal and external communication. Combining those operations in a single prompt makes state, failure handling, and safety controls difficult to inspect.

SupportFlow separates the workflow into specialized components coordinated by a Supervisor Agent. Deterministic routing and retrieval remain available without a model API key; optional model use is limited to response drafting.

## Key Capabilities

- Supervisor orchestration across six specialized agents
- Category, urgency, sentiment, and confidence assessment
- Thresholded policy retrieval with source sections and context previews
- Adapter-based CRM, order, billing, refund, subscription, and ticketing tools
- Explicit tool success/failure records and recoverable workflow errors
- Specialist escalation to Billing, Shipping, Technical, Account, or Human review
- Pydantic contracts for intermediate and final workflow state
- SQLite ticket history and safe, numbered action traces
- JSON-formatted technical events without ticket text or secrets
- 44-ticket evaluation harness with failed cases and confusion examples
- Streamlit inspection views for retrieval, tools, safety, trace, and structured output

## System Architecture

```mermaid
flowchart TD
    UI[Streamlit UI] --> SUP[Supervisor Agent]
    CFG[Configuration] --> UI
    CFG --> SUP
    SUP --> TRIAGE[Triage Agent]
    SUP --> POLICY[Policy Retrieval Agent]
    SUP --> CONTEXT[Customer Context Agent]
    SUP --> RESOLUTION[Resolution Agent]
    SUP --> SAFETY[Safety Agent]
    SUP --> RESPONSE[Response Agent]
    POLICY --> RETRIEVER[Lightweight Policy Retriever]
    RETRIEVER --> KB[(Policy Markdown)]
    CONTEXT --> GATEWAY[Tool Gateway]
    SUP --> GATEWAY
    GATEWAY --> MOCKS[(Synthetic JSON Systems)]
    SUP --> MEMORY[(SQLite Memory)]
    SUP --> OBS[Structured Event Logging]
    EVAL[Evaluation Harness] --> SUP
```

The UI, orchestration, agents, retrieval, tools, memory, evaluation, configuration, and observability layers have separate modules and contracts. See [architecture.md](docs/architecture.md).

## Multi-Agent Workflow

1. The Supervisor validates input and assigns a ticket ID.
2. The Triage Agent returns category, urgency, sentiment, and confidence.
3. The Policy Retrieval Agent expands category terms, ranks policy chunks, and filters by threshold and allowlist.
4. The Customer Context Agent selects mock tools through the gateway.
5. The Resolution Agent recommends an allowed action using policy and business context.
6. The Safety Agent adds risk flags, blocked actions, and approval requirements.
7. The Response Agent drafts grounded customer and internal responses.
8. The Memory Layer persists the validated final result.

Each stage appends a safe `step/component/action/summary` trace entry. The trace records operations and outcomes, not hidden reasoning.

## Retrieval-Augmented Generation

The knowledge base is a Markdown document chunked by second-level policy heading. The lightweight retriever tokenizes each section and applies term-frequency, inverse-document-frequency, and heading-match weights. Category-specific query terms improve recall, while a category allowlist and configurable minimum score reduce unrelated results.

`PolicyRetrievalResult` contains the expanded query, ranked context, relevance scores, and source names. If no policy passes the threshold, the workflow asks for more information instead of inventing policy. This version does not implement embeddings or a vector database.

## Tool Gateway

`ToolGateway` is the audited integration boundary. It routes operations to focused adapters and records name, arguments, success status, output, and error information in `ToolResult`.

Current adapters read synthetic JSON fixtures. Missing records return successful lookups with `found: false`; adapter failures produce failed tool records and domain exceptions. The ticketing adapter creates only a local approval-gated draft.

## MCP-Ready Integration Design

Agents depend on gateway methods rather than fixture formats or transports. Local adapters can therefore be replaced with approved MCP clients or enterprise API adapters while preserving workflow contracts and audit records.

No MCP client or server is implemented in this repository. The architecture is MCP-ready, not MCP-powered. Read-only integrations should precede sensitive write operations, which require separate authorization and idempotency controls.

## Structured Outputs

Pydantic models validate triage, policy retrieval, customer context, resolution, safety review, tool calls, trace steps, workflow errors, and `AgentFinalResult`. Enumerations restrict category, urgency, sentiment, and recommended actions. Confidence fields are bounded from zero to one.

The final result includes ticket identity, original input, every intermediate stage, response drafts, tool records, numbered action trace, recoverable errors, and a UTC timestamp.

## Memory and State Management

`TicketMemory` stores searchable ticket fields plus the complete serialized result in SQLite. The UI displays recent records, while `TicketMemory.get()` reconstructs a validated final result. Evaluation disables persistence.

SQLite keeps local setup small and transparent. It is not intended for concurrent production workloads; a shared deployment should use a managed relational database and migration tooling.

## Safety and Human Approval

The system blocks automatic outbound messaging. Refunds, account-access changes, financial disputes, legal threats, angry customers, critical tickets, and specialist escalations receive explicit risk flags and approval reasons.

Mock tools do not execute external actions. Customer responses, internal notes, and ticketing outputs are drafts for review.

## Evaluation

The harness runs 44 synthetic tickets through the same Supervisor used by the UI. It reports category, urgency, and action accuracy, total tickets, a UTC run timestamp, failed rows, and category confusion examples.

Example local regression output:

```text
category_accuracy    0.954545
urgency_accuracy     1.000000
action_accuracy      1.000000
total_tickets        44
```

Two deliberately ambiguous tickets expose current lexical-classification limitations. These results are regression signals for a synthetic dataset, not estimates of production performance.

## Setup Instructions

Python 3.10 or newer is required.

```bash
python -m venv .venv
```

Activate the environment:

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

```bash
# macOS or Linux
source .venv/bin/activate
```

Install dependencies and create local configuration:

```bash
python -m pip install -r requirements.txt
cp .env.example .env
```

Use `copy .env.example .env` in Windows Command Prompt. An API key is optional; local deterministic drafting is the default fallback.

## Running the Application

```bash
python -m streamlit run app.py
```

Open `http://localhost:8501`. Docker users can run `docker compose up --build`.

## Running Tests

```bash
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
```

GitHub Actions runs the same lint and test commands on pushes and pull requests.

## Running Evaluation

```bash
python -m src.evaluation.evaluator
```

Use `--dataset path/to/tickets.csv` for another compatible dataset. Evaluation is also available from the Streamlit interface with JSON details.

## Example Workflow

For customer `CUST-1002`, submit: `My package has not arrived and the tracking status is late.`

The workflow classifies Delivery/Medium/Frustrated, retrieves only the Shipping Delay Policy, finds order `ORD-502` five days late, recommends Shipping escalation, creates a local ticket draft, requires human approval, and generates responses grounded in those facts.

## Project Structure

```text
app.py                       Streamlit product interface
src/config.py                Environment-backed settings
src/supervisor.py            Workflow orchestration
src/agents/                  Specialized agents
src/retrieval/               Policy chunking and ranking
src/tools/                   Gateway and mock adapters
src/memory.py                SQLite state
src/observability.py         Safe workflow events
src/evaluation/              Evaluation harness
data/                        Synthetic fixtures and labels
tests/                       Unit, contract, edge, and workflow tests
docs/                        Architecture and operating documentation
.github/workflows/tests.yml  Continuous integration
Dockerfile                   Container image
```

## Limitations

- Data is synthetic and business systems are local mocks.
- No real CRM, billing, order, ticketing, messaging, or MCP integration exists.
- Classification and retrieval are lightweight lexical implementations.
- The evaluation dataset is limited and vocabulary-dependent.
- Drafts can be incomplete or incorrect and always require review.
- SQLite is local-only state without migrations or concurrent-write design.
- Authentication, access control, PII controls, and production authorization are absent.

## Future Improvements

- Add embedding and vector-database retrieval with policy versioning
- Implement approved MCP and enterprise API adapters
- Add CRM and ticketing integration sandboxes
- Introduce role-based access control and PII redaction
- Expand evaluation with independent human labels and holdout sets
- Add retrieval groundedness, safety, latency, and cost metrics
- Add feedback collection, routing-drift monitoring, and alerting
- Add managed database and deployment configuration

