"""Supervisor orchestration for the SupportFlow multi-agent workflow."""

from __future__ import annotations

from collections.abc import Callable
from uuid import uuid4

from .agents import (
    CustomerContextAgent,
    PolicyRetrievalAgent,
    ResolutionAgent,
    ResponseAgent,
    SafetyAgent,
    TriageAgent,
)
from .config import get_settings
from .exceptions import AgentExecutionError, MemoryStoreError, RetrievalError, ToolExecutionError
from .logging_config import configure_logging
from .memory import TicketMemory
from .observability import WorkflowObserver
from .schemas import (
    ActionTraceStep,
    AgentFinalResult,
    CustomerContext,
    PolicyRetrievalResult,
    WorkflowError,
)
from .tools import ToolGateway
from .utils import compact


class SupervisorAgent:
    def __init__(
        self,
        triage_agent: TriageAgent | None = None,
        policy_agent: PolicyRetrievalAgent | None = None,
        context_agent: CustomerContextAgent | None = None,
        resolution_agent: ResolutionAgent | None = None,
        safety_agent: SafetyAgent | None = None,
        response_agent: ResponseAgent | None = None,
        gateway_factory: Callable[[], ToolGateway] = ToolGateway,
        memory: TicketMemory | None = None,
    ) -> None:
        configure_logging(get_settings().log_level)
        self.triage_agent = triage_agent or TriageAgent()
        self.policy_agent = policy_agent or PolicyRetrievalAgent()
        self.context_agent = context_agent or CustomerContextAgent()
        self.resolution_agent = resolution_agent or ResolutionAgent()
        self.safety_agent = safety_agent or SafetyAgent()
        self.response_agent = response_agent or ResponseAgent()
        self.gateway_factory = gateway_factory
        self.memory = memory

    def run(self, ticket_text: str, customer_id: str, persist: bool = True) -> AgentFinalResult:
        ticket_text = ticket_text.strip()
        customer_id = customer_id.strip()
        if not ticket_text:
            raise ValueError("Ticket text cannot be empty")
        if not customer_id:
            raise ValueError("Customer ID cannot be empty")

        ticket_id = f"SF-{uuid4().hex[:10].upper()}"
        observer = WorkflowObserver(ticket_id)
        trace: list[ActionTraceStep] = []
        errors: list[WorkflowError] = []

        def add_trace(component: str, action: str, summary: str) -> None:
            trace.append(
                ActionTraceStep(
                    step=len(trace) + 1,
                    component=component,
                    action=action,
                    summary=summary,
                )
            )

        add_trace(
            "Supervisor Agent",
            "Validated ticket intake",
            f"Accepted ticket for customer {customer_id}.",
        )
        observer.record("ticket_received", "supervisor")
        gateway = self.gateway_factory()

        try:
            triage = self.triage_agent.analyze(ticket_text)
        except (ValueError, TypeError) as exc:
            observer.record("triage_failed", "triage_agent", "failed")
            raise AgentExecutionError("Triage Agent could not classify the ticket") from exc
        add_trace(
            "Triage Agent",
            "Classified ticket",
            f"Category: {triage.category.value}; Urgency: {triage.urgency.value}; "
            f"Sentiment: {triage.sentiment.value}; Confidence: {triage.confidence_score:.0%}.",
        )
        observer.record("triage_completed", "triage_agent")

        try:
            policy = self.policy_agent.retrieve(ticket_text, triage)
        except RetrievalError as exc:
            policy = PolicyRetrievalResult(query="", retrieved_context=[], source_sections=[])
            errors.append(
                WorkflowError(
                    component="Policy Retrieval Agent",
                    error_type=type(exc).__name__,
                    message=str(exc),
                    recoverable=True,
                )
            )
        policy_summary = ", ".join(policy.source_sections) or "No policy passed the threshold"
        add_trace("Policy Retrieval Agent", "Retrieved policy context", policy_summary)
        observer.record("retrieval_completed", "policy_retrieval_agent")

        try:
            customer_context = self.context_agent.collect(customer_id, ticket_text, triage, gateway)
        except ToolExecutionError as exc:
            customer_context = CustomerContext(
                customer_id=customer_id,
                profile={"success": False, "found": False},
                tool_results=list(gateway.calls),
            )
            errors.append(
                WorkflowError(
                    component="Customer Context Agent",
                    error_type=type(exc).__name__,
                    message=str(exc),
                    recoverable=True,
                )
            )
        context_tools = ", ".join(call.name for call in customer_context.tool_results)
        add_trace(
            "Customer Context Agent",
            "Called mock tools through Tool Gateway",
            context_tools or "No issue-specific tool completed successfully.",
        )
        observer.record("tools_called", "customer_context_agent")

        escalation = gateway.recommend_escalation(triage.category, triage.urgency, triage.sentiment)
        resolution = self.resolution_agent.decide(
            ticket_text, triage, policy, customer_context, escalation
        )
        add_trace(
            "Resolution Agent",
            "Selected recommended action",
            f"{resolution.recommended_action.value}: {resolution.reason_summary}",
        )

        safety = self.safety_agent.review(ticket_text, triage, resolution)
        safety_summary = ", ".join(safety.risk_flags) or "No elevated risk flags"
        add_trace(
            "Safety / Human Approval Agent",
            "Applied approval controls",
            f"Human approval required; risk flags: {safety_summary}.",
        )
        observer.record("safety_review_completed", "safety_agent")

        if resolution.escalation_required:
            try:
                gateway.create_internal_ticket(
                    summary=compact(ticket_text, 120),
                    priority=triage.urgency.value,
                    team=resolution.escalation_team or "General Support",
                )
                trace[-1].summary += " A local escalation ticket draft was created."
            except ToolExecutionError as exc:
                errors.append(
                    WorkflowError(
                        component="Ticketing Tool",
                        error_type=type(exc).__name__,
                        message=str(exc),
                        recoverable=True,
                    )
                )

        customer_response, internal_note = self.response_agent.draft(
            ticket_text, triage, policy, customer_context, resolution, safety
        )
        add_trace(
            "Response Agent",
            "Generated grounded response drafts",
            "Created customer and internal drafts from policy and mock tool context.",
        )
        observer.record("final_response_generated", "response_agent")

        customer_context.tool_results = list(gateway.calls)
        errors.extend(
            WorkflowError(
                component=call.name,
                error_type="ToolExecutionError",
                message=call.error or "Tool call failed",
                recoverable=True,
            )
            for call in gateway.calls
            if not call.success and not any(error.component == call.name for error in errors)
        )
        result = AgentFinalResult(
            ticket_id=ticket_id,
            customer_id=customer_id,
            original_ticket=ticket_text,
            triage=triage,
            retrieved_policy_context=policy,
            customer_context=customer_context,
            resolution=resolution,
            safety_review=safety,
            customer_response=customer_response,
            internal_note=internal_note,
            tools_called=list(gateway.calls),
            action_trace=trace,
            errors=errors,
        )
        if persist:
            add_trace(
                "Memory Layer",
                "Persisted workflow result",
                f"Saved ticket {ticket_id} to SQLite history.",
            )
            result.action_trace = trace
            try:
                (self.memory or TicketMemory()).save(result)
                observer.record("ticket_saved", "memory_layer")
            except MemoryStoreError as exc:
                trace[-1].summary = "Ticket could not be saved to SQLite history."
                result.errors.append(
                    WorkflowError(
                        component="Memory Layer",
                        error_type=type(exc).__name__,
                        message=str(exc),
                        recoverable=True,
                    )
                )
                observer.record("ticket_save_failed", "memory_layer", "failed")
        return result
