import pytest

from src.evaluation.evaluator import evaluate


def test_evaluator_calculates_metrics():
    report = evaluate()

    assert set(report.metrics) == {
        "category_accuracy",
        "urgency_accuracy",
        "action_accuracy",
    }
    assert all(0 <= value <= 1 for value in report.metrics.values())
    assert hasattr(report.failed_cases, "columns")
    assert report.total_tickets >= 40
    assert report.evaluated_at.tzinfo is not None


def test_evaluator_rejects_missing_columns(tmp_path):
    dataset = tmp_path / "invalid.csv"
    dataset.write_text("ticket_text,expected_category\nWhere is it?,Delivery\n", encoding="utf-8")

    with pytest.raises(ValueError, match="missing columns"):
        evaluate(dataset)
