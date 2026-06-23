"""Policy retrieval agent."""

from __future__ import annotations

from ..config import get_settings
from ..retrieval import KnowledgeRetriever
from ..schemas import Category, PolicyRetrievalResult, TriageResult

PRIMARY_POLICY: dict[Category, set[str]] = {
    Category.BILLING: {"Duplicate Charge Policy", "Subscription Policy"},
    Category.REFUND: {"Refund Policy"},
    Category.DELIVERY: {"Shipping Delay Policy"},
    Category.ACCOUNT_ACCESS: {"Password Reset Policy"},
    Category.CANCELLATION: {"Cancellation Policy", "Subscription Policy"},
    Category.PRODUCT_ISSUE: {"Product Defect Policy", "Refund Policy"},
    Category.TECHNICAL_SUPPORT: {"Technical Support Policy"},
    Category.COMPLAINT: {"Complaint Handling Policy"},
    Category.GENERAL_QUESTION: {"Subscription Policy"},
}

SECONDARY_SIGNALS: dict[str, set[str]] = {
    "refund": {"Refund Policy"},
    "duplicate": {"Duplicate Charge Policy"},
    "charged twice": {"Duplicate Charge Policy"},
    "subscription": {"Subscription Policy"},
    "cancel": {"Cancellation Policy"},
    "password": {"Password Reset Policy"},
    "delivery": {"Shipping Delay Policy"},
    "package": {"Shipping Delay Policy"},
    "broken": {"Product Defect Policy"},
}

CATEGORY_QUERY_TERMS: dict[Category, str] = {
    Category.BILLING: "billing charge payment invoice duplicate",
    Category.REFUND: "refund return eligibility purchase",
    Category.DELIVERY: "shipping shipment delivery tracking delay package",
    Category.ACCOUNT_ACCESS: "password reset login account takeover verification",
    Category.CANCELLATION: "cancel cancellation subscription renewal",
    Category.PRODUCT_ISSUE: "product defective damaged replacement",
    Category.TECHNICAL_SUPPORT: "technical error troubleshooting app",
    Category.COMPLAINT: "complaint service experience human review",
    Category.GENERAL_QUESTION: "subscription plans account information",
}


class PolicyRetrievalAgent:
    def __init__(self, retriever: KnowledgeRetriever | None = None) -> None:
        self.retriever = retriever or KnowledgeRetriever()

    def retrieve(self, ticket_text: str, triage: TriageResult) -> PolicyRetrievalResult:
        query = f"{CATEGORY_QUERY_TERMS[triage.category]} {ticket_text}"
        allowed_sections = set(PRIMARY_POLICY[triage.category])
        normalized_ticket = ticket_text.lower()
        for signal, sections in SECONDARY_SIGNALS.items():
            if signal in normalized_ticket:
                allowed_sections.update(sections)
        settings = get_settings()
        candidates = self.retriever.search(
            query,
            top_k=len(self.retriever.sections),
            min_score=settings.retrieval_min_score,
        )
        chunks = [chunk for chunk in candidates if chunk.section in allowed_sections][
            : settings.retrieval_top_k
        ]
        return PolicyRetrievalResult(
            query=query,
            retrieved_context=chunks,
            source_sections=[chunk.section for chunk in chunks],
        )
