"""Lexical knowledge-base retrieval for support policies."""

from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path

from ..config import get_settings
from ..exceptions import RetrievalError
from ..schemas import RetrievedPolicyChunk
from ..utils import tokenize


class KnowledgeRetriever:
    def __init__(self, knowledge_path: str | Path | None = None) -> None:
        self.path = Path(knowledge_path or get_settings().knowledge_base_path)
        self.sections = self._load_sections()

    def _load_sections(self) -> list[tuple[str, str]]:
        try:
            text = self.path.read_text(encoding="utf-8")
        except OSError as exc:
            raise RetrievalError(f"Unable to load knowledge base: {self.path.name}") from exc
        sections = re.split(r"^##\s+", text, flags=re.MULTILINE)[1:]
        return [
            (heading.strip(), body.strip())
            for section in sections
            for heading, _, body in [section.partition("\n")]
        ]

    def search(
        self, query: str, top_k: int | None = None, min_score: float | None = None
    ) -> list[RetrievedPolicyChunk]:
        settings = get_settings()
        top_k = top_k or settings.retrieval_top_k
        min_score = settings.retrieval_min_score if min_score is None else min_score
        query_terms = tokenize(query)
        if not query_terms:
            return []
        documents = [tokenize(f"{heading} {body}") for heading, body in self.sections]
        document_frequency = Counter(
            term for term in set(query_terms) for document in documents if term in document
        )
        ranked: list[RetrievedPolicyChunk] = []
        for (heading, body), terms in zip(self.sections, documents, strict=True):
            counts = Counter(terms)
            score = 0.0
            for term in query_terms:
                if counts[term]:
                    inverse_frequency = (
                        math.log((len(documents) + 1) / (document_frequency[term] + 1)) + 1
                    )
                    score += (1 + math.log(counts[term])) * inverse_frequency
            score += 1.5 * sum(term in tokenize(heading) for term in query_terms)
            if score >= min_score:
                ranked.append(
                    RetrievedPolicyChunk(section=heading, content=body, score=round(score, 3))
                )
        return sorted(ranked, key=lambda chunk: chunk.score, reverse=True)[:top_k]
