"""Human-approval and sensitive-action policy agent."""

from __future__ import annotations

from ..schemas import Category, ResolutionDecision, SafetyReview, Sentiment, TriageResult, Urgency


class SafetyAgent:
    def review(
        self, ticket_text: str, triage: TriageResult, resolution: ResolutionDecision
    ) -> SafetyReview:
        text = ticket_text.lower()
        flags: list[str] = []
        blocked_actions = ["send_customer_message"]

        if triage.category == Category.REFUND or "refund" in text:
            flags.append("refund_request")
            blocked_actions.append("issue_refund")
        if triage.category == Category.ACCOUNT_ACCESS:
            flags.append("account_access_change")
            blocked_actions.append("modify_account")
        if triage.sentiment == Sentiment.ANGRY:
            flags.append("angry_customer")
        if any(term in text for term in {"legal", "lawyer", "sue", "regulator"}):
            flags.append("legal_threat")
        if triage.category == Category.BILLING:
            flags.append("financial_dispute")
            blocked_actions.append("modify_billing_record")
        if triage.urgency == Urgency.CRITICAL:
            flags.append("critical_ticket")
        if resolution.escalation_required:
            flags.append("specialist_escalation")

        flags = list(dict.fromkeys(flags))
        blocked_actions = list(dict.fromkeys(blocked_actions))
        reason = (
            "Sensitive or high-risk signals require explicit support-agent approval."
            if flags
            else "All response drafts require support-agent review before use."
        )
        return SafetyReview(
            requires_human_approval=True,
            risk_flags=flags,
            blocked_actions=blocked_actions,
            approval_reason=reason,
        )
