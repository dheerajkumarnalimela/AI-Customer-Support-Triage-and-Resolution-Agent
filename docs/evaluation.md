# Evaluation

## Dataset

`data/sample_tickets.csv` contains 44 synthetic tickets across all nine categories. Rows include a synthetic customer fixture ID and expected category, urgency, and action. Four ambiguous phrasings exercise known lexical limitations.

## Metrics

The harness reports exact-match category, urgency, and action accuracy, total ticket count, a UTC timestamp, failed rows, and up to ten category confusion examples.

Current local regression results:

```text
category_accuracy    0.954545
urgency_accuracy     1.000000
action_accuracy      1.000000
total_tickets        44
```

The two category failures involve overlapping product/technical and subscription/billing language. They remain in the dataset to prevent the evaluation from presenting a tuned perfect result.

## Run evaluation

```bash
python -m src.evaluation.evaluator
```

Use `--dataset path/to/tickets.csv` for another CSV containing `ticket_text`, `expected_category`, `expected_urgency`, and `expected_action`. `customer_id` is optional.

## Interpretation and limitations

This is a regression harness, not a production quality estimate. The data is synthetic, small, and related to the rule vocabulary. A production program should add independent human labels, train/validation/holdout separation, per-class precision and recall, confidence calibration, retrieval relevance, groundedness, safety review, adapter failures, latency, and cost.

