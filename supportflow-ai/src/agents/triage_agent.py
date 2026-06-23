"""Deterministic ticket category, urgency, and sentiment analysis."""

from __future__ import annotations

from collections import defaultdict

from ..schemas import Category, Sentiment, TriageResult, Urgency
from ..utils import tokenize

CATEGORY_TERMS: dict[Category, set[str]] = {
    Category.BILLING: {
        "charge",
        "charged",
        "billing",
        "invoice",
        "payment",
        "card",
        "fee",
        "price",
        "duplicate",
    },
    Category.REFUND: {"refund", "money", "return", "reimburse", "reimbursement"},
    Category.DELIVERY: {
        "delivery",
        "delivered",
        "shipping",
        "shipment",
        "package",
        "tracking",
        "late",
        "arrive",
        "courier",
    },
    Category.ACCOUNT_ACCESS: {
        "password",
        "login",
        "locked",
        "signin",
        "account",
        "access",
        "reset",
        "verification",
        "recovery",
    },
    Category.CANCELLATION: {
        "cancel",
        "cancelled",
        "cancellation",
        "unsubscribe",
        "terminate",
        "renewal",
        "renewed",
    },
    Category.PRODUCT_ISSUE: {
        "broken",
        "defect",
        "defective",
        "damaged",
        "missing",
        "faulty",
        "product",
        "replacement",
        "device",
    },
    Category.TECHNICAL_SUPPORT: {
        "error",
        "bug",
        "crash",
        "app",
        "website",
        "sync",
        "install",
        "technical",
        "code",
        "loading",
    },
    Category.COMPLAINT: {
        "complaint",
        "unacceptable",
        "terrible",
        "awful",
        "manager",
        "disappointed",
        "service",
    },
    Category.GENERAL_QUESTION: {
        "how",
        "what",
        "where",
        "when",
        "question",
        "information",
        "available",
    },
}

PHRASE_BOOSTS = {
    "duplicate charge": Category.BILLING,
    "charged twice": Category.BILLING,
    "money back": Category.REFUND,
    "reset my password": Category.ACCOUNT_ACCESS,
    "can't log in": Category.ACCOUNT_ACCESS,
    "cannot log in": Category.ACCOUNT_ACCESS,
    "stop my subscription": Category.CANCELLATION,
    "not arrived": Category.DELIVERY,
    "changed my recovery": Category.ACCOUNT_ACCESS,
    "cancelled but was renewed": Category.CANCELLATION,
    "deleted my data": Category.TECHNICAL_SUPPORT,
}


class TriageAgent:
    """Produce a repeatable triage result without requiring a model call."""

    def analyze(self, ticket_text: str) -> TriageResult:
        text = ticket_text.lower().strip()
        words = tokenize(text)
        scores: defaultdict[Category, float] = defaultdict(float)

        for category, terms in CATEGORY_TERMS.items():
            scores[category] += len(set(words) & terms)
        for phrase, category in PHRASE_BOOSTS.items():
            if phrase in text:
                scores[category] += 2.5
        if "refund" in words or "money back" in text:
            scores[Category.REFUND] += 2

        category = (
            max(scores, key=scores.get) if any(scores.values()) else Category.GENERAL_QUESTION
        )
        top_score = scores.get(category, 0)
        ranked_scores = sorted(scores.values(), reverse=True)
        runner_up = ranked_scores[1] if len(ranked_scores) > 1 else 0
        confidence = (
            0.45
            if not top_score
            else min(0.96, 0.52 + 0.09 * top_score + 0.04 * max(0, top_score - runner_up))
        )

        word_set = set(words)
        critical_terms = {
            "fraud",
            "stolen",
            "hacked",
            "breach",
            "unsafe",
            "injury",
            "legal",
            "emergency",
        }
        high_terms = {
            "urgent",
            "urgently",
            "immediately",
            "asap",
            "twice",
            "duplicate",
            "locked",
            "overdue",
            "failed",
            "charged",
        }
        medium_terms = {
            "late",
            "broken",
            "cancel",
            "cancelled",
            "refund",
            "missing",
            "cannot",
            "can't",
            "reset",
        }
        if word_set & critical_terms or "deleted my data" in text or "changed my recovery" in text:
            urgency = Urgency.CRITICAL
        elif word_set & high_terms or "right now" in text:
            urgency = Urgency.HIGH
        elif word_set & medium_terms:
            urgency = Urgency.MEDIUM
        else:
            urgency = Urgency.LOW

        angry_terms = {"furious", "outraged", "unacceptable", "terrible", "awful", "hate", "angry"}
        frustrated_terms = {
            "frustrated",
            "disappointed",
            "annoyed",
            "upset",
            "broken",
            "failed",
            "late",
        }
        confused_terms = {"confused", "unclear", "understand", "why"}
        positive_terms = {"thanks", "thank", "great", "love", "happy", "appreciate"}
        if word_set & angry_terms:
            sentiment = Sentiment.ANGRY
        elif word_set & frustrated_terms:
            sentiment = Sentiment.FRUSTRATED
        elif word_set & confused_terms:
            sentiment = Sentiment.CONFUSED
        elif word_set & positive_terms:
            sentiment = Sentiment.POSITIVE
        else:
            sentiment = Sentiment.NEUTRAL

        return TriageResult(
            category=category,
            urgency=urgency,
            sentiment=sentiment,
            confidence_score=round(confidence, 2),
        )
