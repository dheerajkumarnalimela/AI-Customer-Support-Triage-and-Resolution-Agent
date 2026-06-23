"""SQLite persistence for completed supervisor workflows."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .config import get_settings
from .exceptions import MemoryStoreError
from .schemas import AgentFinalResult


class TicketMemory:
    def __init__(self, db_path: str | Path | None = None) -> None:
        configured_path = db_path or get_settings().database_path
        self.db_path = Path(configured_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        try:
            connection = sqlite3.connect(self.db_path)
            connection.row_factory = sqlite3.Row
            return connection
        except sqlite3.Error as exc:
            raise MemoryStoreError("Unable to connect to ticket history") from exc

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tickets (
                    ticket_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL,
                    ticket_text TEXT NOT NULL,
                    category TEXT NOT NULL,
                    urgency TEXT NOT NULL,
                    sentiment TEXT NOT NULL,
                    recommended_action TEXT NOT NULL,
                    escalation_required INTEGER NOT NULL,
                    confidence_score REAL NOT NULL,
                    customer_response TEXT NOT NULL,
                    internal_note TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def save(self, result: AgentFinalResult) -> None:
        try:
            with self._connect() as connection:
                connection.execute(
                    """
                INSERT OR REPLACE INTO tickets (
                    ticket_id, customer_id, ticket_text, category, urgency, sentiment,
                    recommended_action, escalation_required, confidence_score, customer_response,
                    internal_note, result_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        result.ticket_id,
                        result.customer_id,
                        result.original_ticket,
                        result.triage.category.value,
                        result.triage.urgency.value,
                        result.triage.sentiment.value,
                        result.resolution.recommended_action.value,
                        int(result.resolution.escalation_required),
                        result.triage.confidence_score,
                        result.customer_response,
                        result.internal_note,
                        json.dumps(result.model_dump(mode="json")),
                        result.created_at.isoformat(),
                    ),
                )
        except sqlite3.Error as exc:
            raise MemoryStoreError("Unable to save ticket history") from exc

    def recent(self, limit: int = 50) -> list[dict]:
        if not 1 <= limit <= 500:
            raise ValueError("History limit must be between 1 and 500")
        try:
            with self._connect() as connection:
                rows = connection.execute(
                    """
                SELECT ticket_id, customer_id, category, urgency, sentiment,
                       recommended_action, escalation_required, confidence_score, created_at
                FROM tickets ORDER BY created_at DESC LIMIT ?
                """,
                    (limit,),
                ).fetchall()
        except sqlite3.Error as exc:
            raise MemoryStoreError("Unable to read ticket history") from exc
        return [dict(row) for row in rows]

    def get(self, ticket_id: str) -> AgentFinalResult | None:
        try:
            with self._connect() as connection:
                row = connection.execute(
                    "SELECT result_json FROM tickets WHERE ticket_id = ?", (ticket_id,)
                ).fetchone()
        except sqlite3.Error as exc:
            raise MemoryStoreError("Unable to read stored ticket") from exc
        return AgentFinalResult.model_validate_json(row["result_json"]) if row else None
