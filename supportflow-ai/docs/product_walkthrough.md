# Product Walkthrough

## Start SupportFlow

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open `http://localhost:8501`. The application runs without an API key by using deterministic response drafting.

## Delayed package

Choose **Delayed package**, enter `CUST-1002`, and analyze the ticket. Expected evidence:

- Delivery, Medium urgency, Frustrated sentiment
- Shipping Delay Policy only
- `ORD-502`, ParcelPost, five-day delay
- Shipping team escalation
- customer and internal drafts containing those facts
- approval required and outbound messaging blocked

Inspect **Retrieved context**, **Customer context**, **Tool calls**, **Safety review**, **Agent trace**, and **Structured output**.

## Additional scenarios

The sidebar includes duplicate charge, refund, password reset, angry complaint, subscription cancellation, account takeover, and product defect cases. Use the matching synthetic account where relevant:

- `CUST-1001`: duplicate billing records and recent order
- `CUST-1002`: delayed shipment
- `CUST-1003`: cancelled subscription and older order
- `CUST-1004`: trial subscription
- `CUST-1005`: enterprise account and product order

## Evaluation and history

Run the evaluation section to view total cases, metrics, failed examples, timestamp, and JSON. Completed ticket analyses appear in SQLite-backed history. Both features use local state only.

All business data is synthetic. Tool calls, internal tickets, and responses are local decision-support artifacts and perform no external action.

