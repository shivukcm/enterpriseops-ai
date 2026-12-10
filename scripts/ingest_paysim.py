"""
scripts/ingest_paysim.py — Convert PaySim CSV into sample_transactions.json.

Reads the PaySim synthetic financial transaction dataset and produces a
representative JSON sample used by the frontend dashboard and evaluation.

Preserves: amounts, transaction types, fraud labels, origin/destination
accounts, old/new balances, gateway assignment, and failure codes.

Output: data/seed/sample_transactions.json

PaySim records are kept separate from Olist transactional records.
"""

import json
import random
from pathlib import Path

import pandas as pd

PAYSIM_CSV = Path("data/seed/PS_20174392719_1491204439457_log.csv")
OUTPUT_JSON = Path("data/seed/sample_transactions.json")

SAMPLE_SIZE = 50
FRAUD_COUNT = 25
NON_FRAUD_COUNT = 25
RANDOM_SEED = 42

TYPE_TO_METHOD = {
    "PAYMENT": "CARD",
    "TRANSFER": "NETBANKING",
    "CASH_OUT": "WALLET",
    "DEBIT": "CARD",
    "CREDIT": "CARD",
}

GATEWAYS = ["STRIPE", "RAZORPAY", "PAYPAL"]


def main() -> None:
    if not PAYSIM_CSV.exists():
        raise FileNotFoundError(f"PaySim CSV not found: {PAYSIM_CSV}")

    df = pd.read_csv(PAYSIM_CSV)

    fraud_sample = df[df["isFraud"] == 1].sample(n=FRAUD_COUNT, random_state=RANDOM_SEED)
    non_fraud_sample = df[df["isFraud"] == 0].sample(n=NON_FRAUD_COUNT, random_state=RANDOM_SEED)
    sample = pd.concat([fraud_sample, non_fraud_sample]).sample(frac=1, random_state=RANDOM_SEED).reset_index(drop=True)

    records = []
    for idx, row in sample.iterrows():
        txn_type = row["type"]
        is_fraud = bool(row["isFraud"])
        method = TYPE_TO_METHOD.get(txn_type, "CARD")
        gateway = GATEWAYS[idx % len(GATEWAYS)]
        status = "FAILED" if is_fraud else "SUCCESS"
        failure_code = "E1002" if is_fraud else None
        failure_reason = (
            f"FRAUD_DETECTION_BLOCK: risk score exceeded threshold 0.85 "
            f"(PaySim type={txn_type}, step={int(row['step'])})"
            if is_fraud
            else None
        )
        records.append(
            {
                "payment_ref": f"PAYSIM-{int(row['step'])}-{row['nameOrig']}",
                "amount": float(row["amount"]),
                "currency": "USD",
                "method": method,
                "gateway": gateway,
                "status": status,
                "failure_code": failure_code,
                "failure_reason": failure_reason,
                "paysim_type": txn_type,
                "is_fraud": is_fraud,
                "is_flagged_fraud": bool(row["isFlaggedFraud"]),
                "name_orig": row["nameOrig"],
                "name_dest": row["nameDest"],
                "old_balance_orig": float(row["oldbalanceOrg"]),
                "new_balance_orig": float(row["newbalanceOrig"]),
                "old_balance_dest": float(row["oldbalanceDest"]),
                "new_balance_dest": float(row["newbalanceDest"]),
                "step": int(row["step"]),
            }
        )

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, "w") as f:
        json.dump(records, f, indent=2)

    print(f"Wrote {len(records)} PaySim records to {OUTPUT_JSON}")
    print(f"  Fraud: {sum(1 for r in records if r['is_fraud'])}")
    print(f"  Non-fraud: {sum(1 for r in records if not r['is_fraud'])}")


if __name__ == "__main__":
    main()