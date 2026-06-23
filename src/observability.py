"""Safe technical event recording for workflow observability."""

from __future__ import annotations

import logging
from time import perf_counter

logger = logging.getLogger("supportflow.workflow")


class WorkflowObserver:
    def __init__(self, ticket_id: str) -> None:
        self.ticket_id = ticket_id
        self.started_at = perf_counter()

    def record(self, event_name: str, component: str, status: str = "completed") -> None:
        logger.info(
            event_name.replace("_", " "),
            extra={
                "event_name": event_name,
                "ticket_id": self.ticket_id,
                "component": component,
                "status": status,
                "duration_ms": round((perf_counter() - self.started_at) * 1000, 2),
            },
        )
