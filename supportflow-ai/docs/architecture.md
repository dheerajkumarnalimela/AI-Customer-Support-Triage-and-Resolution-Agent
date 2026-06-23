# Architecture

SupportFlow separates presentation, orchestration, domain agents, retrieval, integrations, state, evaluation, configuration, and observability. Pydantic models define state boundaries; domain exceptions identify expected failures.

## Layers

| Layer | Modules | Responsibility |
|---|---|---|
| UI | `app.py` | Input, status cards, evidence inspection, history, evaluation |
| Configuration | `src/config.py` | Environment-backed paths, model, logging, retrieval settings |
| Orchestration | `src/supervisor.py` | Workflow order, ticket identity, traces, errors, persistence |
| Specialized agents | `src/agents/` | Triage, policy, context, resolution, safety, drafting |
| Retrieval | `src/retrieval/` | Markdown chunking, lexical ranking, threshold filtering |
| Tool gateway | `src/tools/` | Audited adapter routing and tool result contracts |
| Memory | `src/memory.py` | SQLite storage and validated result reconstruction |
| Evaluation | `src/evaluation/` | Repeatable labeled-dataset scoring |
| Observability | `src/logging_config.py`, `src/observability.py` | JSON technical events without ticket text |

## Data flow

```mermaid
sequenceDiagram
    participant UI
    participant S as Supervisor
    participant A as Specialized Agents
    participant R as Retriever
    participant G as Tool Gateway
    participant M as SQLite
    participant O as Event Logger
    UI->>S: customer_id, ticket_text
    S->>O: ticket_received
    S->>A: triage
    A-->>S: TriageResult
    S->>R: expanded policy query
    R-->>S: PolicyRetrievalResult
    S->>G: selected mock operations
    G-->>S: ToolResult records
    S->>A: resolution and safety review
    A-->>S: decisions and approval controls
    S->>A: grounded drafting
    A-->>S: customer and internal drafts
    S->>M: AgentFinalResult
    S-->>UI: validated result
```

## Failure handling

Retrieval, tool, memory, and agent boundaries have domain exceptions. Recoverable retrieval and tool failures are represented in `AgentFinalResult.errors` and steer the resolution toward follow-up rather than unsupported action. Memory failures are reported in the result and event stream. Fatal triage failures raise `AgentExecutionError` because later stages cannot proceed safely.

## Observability

`WorkflowObserver` emits JSON-formatted events for intake, triage, retrieval, tools, safety, response generation, and persistence. Events contain ticket ID, component, status, and elapsed milliseconds. They intentionally omit ticket text, model prompts, tool payloads, API keys, and hidden reasoning.

Batch evaluation suppresses per-ticket INFO events to keep command output usable.

## Design Decisions

- **Multi-agent orchestration:** separates failure domains and makes intermediate state inspectable.
- **Human approval:** prevents generated text or mock decisions from becoming real customer actions.
- **Structured outputs:** provide validation, stable UI contracts, and serializable audit state.
- **SQLite:** keeps local state dependency-free and easy to inspect; it is not a scale claim.
- **Mock tools:** permit repeatable tests without customer data or external side effects.
- **Adapter gateway:** isolates transport and record-shape changes from agent logic.
- **Lightweight retrieval:** matches the small policy corpus and remains deterministic in version 1.
- **MCP-ready boundary:** future MCP or API adapters can implement the same gateway operations without changing agent contracts.

