"""Offline evaluation for deterministic triage and routing behavior."""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from ..supervisor import SupervisorAgent
from ..utils import DATA_DIR


@dataclass
class EvaluationReport:
    metrics: dict[str, float]
    failed_cases: pd.DataFrame
    confusion_examples: list[dict[str, str]]
    total_tickets: int
    evaluated_at: datetime


def evaluate(dataset_path: str | Path = DATA_DIR / "sample_tickets.csv") -> EvaluationReport:
    dataset = pd.read_csv(dataset_path)
    required_columns = {
        "ticket_text",
        "expected_category",
        "expected_urgency",
        "expected_action",
    }
    missing_columns = required_columns - set(dataset.columns)
    if missing_columns:
        raise ValueError(f"Evaluation dataset is missing columns: {sorted(missing_columns)}")

    supervisor = SupervisorAgent()
    predictions = []
    workflow_logger = logging.getLogger("supportflow.workflow")
    previous_level = workflow_logger.level
    workflow_logger.setLevel(logging.WARNING)
    try:
        for row in dataset.itertuples(index=False):
            customer_id = str(getattr(row, "customer_id", "CUST-1001"))
            result = supervisor.run(row.ticket_text, customer_id, persist=False)
            predictions.append(
                {
                    "predicted_category": result.triage.category.value,
                    "predicted_urgency": result.triage.urgency.value,
                    "predicted_action": result.resolution.recommended_action.value,
                }
            )
    finally:
        workflow_logger.setLevel(previous_level)

    scored = pd.concat([dataset, pd.DataFrame(predictions)], axis=1)
    metrics = {
        "category_accuracy": float((scored.expected_category == scored.predicted_category).mean()),
        "urgency_accuracy": float((scored.expected_urgency == scored.predicted_urgency).mean()),
        "action_accuracy": float((scored.expected_action == scored.predicted_action).mean()),
    }
    failed_cases = scored[
        (scored.expected_category != scored.predicted_category)
        | (scored.expected_urgency != scored.predicted_urgency)
        | (scored.expected_action != scored.predicted_action)
    ].copy()
    confusion_examples = [
        {
            "ticket_text": str(row.ticket_text),
            "expected_category": str(row.expected_category),
            "predicted_category": str(row.predicted_category),
        }
        for row in failed_cases.head(10).itertuples(index=False)
        if row.expected_category != row.predicted_category
    ]
    return EvaluationReport(
        metrics=metrics,
        failed_cases=failed_cases,
        confusion_examples=confusion_examples,
        total_tickets=len(scored),
        evaluated_at=datetime.now(timezone.utc),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate SupportFlow on labeled tickets")
    parser.add_argument("--dataset", default=str(DATA_DIR / "sample_tickets.csv"))
    args = parser.parse_args()
    report = evaluate(args.dataset)
    print(pd.Series(report.metrics).to_string())
    print(f"evaluated_at         {report.evaluated_at.isoformat()}")
    print(f"total_tickets        {report.total_tickets}")
    print("\nFailed cases:")
    print(
        report.failed_cases.head(20).to_string(index=False)
        if not report.failed_cases.empty
        else "None"
    )


if __name__ == "__main__":
    main()
