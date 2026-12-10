"""
scripts/prepare_evaluation.py — Convert RAGBench TechQA Parquet to evaluation JSON.

Reads the RAGBench TechQA test Parquet file and converts it into the
evaluation dataset JSON format used by the AIEvaluator.

Maps RAGBench fields to the evaluation schema:
  - id -> id
  - question -> question
  - response -> expected_answer
  - question keywords -> context_keywords
  - dataset_name -> dataset
  - adherence_score, ragas_faithfulness, ragas_context_relevance -> preserved

Output: data/evaluation_dataset.json

RAGBench evaluation is kept separate from any Stripe-specific evaluation.
"""

import json
from pathlib import Path

import pandas as pd

PARQUET_PATH = Path("data/evaluation/test-00000-of-00001 (1).parquet")
OUTPUT_JSON = Path("data/evaluation_dataset.json")


def main() -> None:
    if not PARQUET_PATH.exists():
        raise FileNotFoundError(f"Parquet file not found: {PARQUET_PATH}")

    df = pd.read_parquet(PARQUET_PATH)

    records = []
    for _, row in df.iterrows():
        question = str(row.get("question", ""))
        expected_answer = str(row.get("response", ""))
        keywords = [w for w in question.lower().split() if len(w) > 3][:5]

        def clean_value(v):
            if pd.isna(v):
                return None
            if hasattr(v, "item"):
                return v.item()
            return v

        records.append(
            {
                "id": str(row.get("id", "")),
                "question": question,
                "expected_answer": expected_answer,
                "context_keywords": keywords,
                "dataset": "ragbench_techqa",
                "documents": str(row.get("documents", "")),
                "adherence_score": clean_value(row.get("adherence_score")),
                "ragas_faithfulness": clean_value(row.get("ragas_faithfulness")),
                "ragas_context_relevance": clean_value(row.get("ragas_context_relevance")),
            }
        )

    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, "w") as f:
        json.dump(records, f, indent=2, default=str)

    print(f"Wrote {len(records)} evaluation records to {OUTPUT_JSON}")


if __name__ == "__main__":
    main()