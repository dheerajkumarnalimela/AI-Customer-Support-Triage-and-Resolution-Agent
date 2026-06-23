"""Local draft ticket adapter with no external side effects."""

from __future__ import annotations

from typing import Any
from uuid import uuid4


class TicketingTool:
    def create_internal_ticket(self, summary: str, priority: str, team: str) -> dict[str, Any]:
        return {
            "success": True,
            "internal_ticket_id": f"DRAFT-{uuid4().hex[:8].upper()}",
            "summary": summary,
            "priority": priority,
            "team": team,
            "status": "draft_for_human_approval",
        }
