"""Prompts for optional model-assisted response drafting."""

SYSTEM_PROMPT = """You draft support responses for an authorized human agent to review.
Use only the supplied ticket, policy, and tool facts. Do not claim that a refund,
account update, message, or escalation has been completed. Return a JSON object with
customer_response and internal_note. Keep both fields concise and factual."""

RESPONSE_PROMPT = """Ticket: {ticket_text}
Triage: {triage}
Resolution: {resolution}
Safety review: {safety_review}
Policy context: {policy_context}
Customer context: {customer_context}

Draft an empathetic customer response and a factual internal support note. Do not
mention internal confidence scores, agent names, or tool implementation details."""
