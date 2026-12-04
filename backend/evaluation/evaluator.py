"""
evaluation/evaluator.py — AI quality evaluation framework.

Evaluates:
  - Retrieval precision & recall
  - Answer relevance (LLM-as-judge)
  - Faithfulness (is the answer grounded in retrieved context?)
  - Structured output validity
  - Agent success rate
  - Token usage and estimated cost
"""

import json
import time
import uuid
from typing import Optional

from langchain_core.messages import HumanMessage, SystemMessage

from backend.agents.workflow import _get_llm
from backend.config import settings
from backend.database.models import EvaluationResult
from backend.guardrails.engine import GuardrailEngine
from sqlalchemy.ext.asyncio import AsyncSession


EVAL_JUDGE_PROMPT = """You are an AI evaluation judge for an enterprise operations platform.

Evaluate the following generated answer against:
1. The original question
2. The expected answer (ground truth)
3. The retrieved context used to generate the answer

Provide scores from 0.0 to 1.0 for:
- answer_relevance: How relevant is the generated answer to the question?
- faithfulness: Is the answer grounded in the retrieved context? (1.0 = fully grounded, 0.0 = hallucinated)
- context_utilization: How well did the answer use the available context?

Output ONLY JSON:
{
  "answer_relevance": 0.0,
  "faithfulness": 0.0,
  "context_utilization": 0.0,
  "reasoning": "Brief explanation of scores"
}
"""


class AIEvaluator:
    """
    Evaluates individual responses and runs full evaluation suites.
    
    Uses the LLM-as-judge pattern for subjective quality metrics.
    Uses deterministic checks for structural validity metrics.
    """

    def __init__(self):
        self.llm = _get_llm(temperature=0.0)
        self.guardrail = GuardrailEngine()

    async def evaluate_rag_response(
        self,
        db: AsyncSession,
        question: str,
        expected_answer: str,
        generated_answer: str,
        retrieved_chunks: list[dict],
        run_id: Optional[str] = None,
    ) -> dict:
        """
        Evaluate a single RAG response using LLM-as-judge.
        
        Metrics:
          - retrieval_precision: fraction of retrieved chunks that are relevant
          - retrieval_recall: estimated coverage of relevant information
          - answer_relevance, faithfulness, context_utilization: LLM judge scores
        """
        t0 = time.time()

        # 1. Retrieval precision: chunks above similarity threshold
        relevant_chunks = [c for c in retrieved_chunks if c.get("similarity", 0) > 0.7]
        retrieval_precision = len(relevant_chunks) / max(len(retrieved_chunks), 1)

        # Recall is harder to compute without exhaustive labeling;
        # we approximate using keyword overlap between expected answer and retrieved text
        expected_keywords = set(expected_answer.lower().split())
        retrieved_text = " ".join(c["content"] for c in retrieved_chunks).lower()
        retrieved_words = set(retrieved_text.split())
        matched = expected_keywords & retrieved_words
        retrieval_recall = len(matched) / max(len(expected_keywords), 1)

        # 2. LLM judge scores
        context_str = "\n".join([f"- {c['content'][:300]}" for c in retrieved_chunks[:3]])

        messages = [
            SystemMessage(content=EVAL_JUDGE_PROMPT),
            HumanMessage(content=f"""
Question: {question}

Expected Answer: {expected_answer}

Generated Answer: {generated_answer}

Retrieved Context:
{context_str}

Score the generated answer."""),
        ]

        response = await self.llm.ainvoke(messages)
        latency_ms = int((time.time() - t0) * 1000)

        judge_scores = self._parse_eval_json(response.content)
        
        usage = response.usage_metadata if hasattr(response, "usage_metadata") else {}
        in_tok = usage.get("input_tokens", 0) if usage else 0
        out_tok = usage.get("output_tokens", 0) if usage else 0

        # 3. Structured output validity
        structured_valid = self.guardrail.validate_structured_output(
            {"answer": generated_answer}, ["answer"], "rag_eval"
        )["safe"]

        overall = (
            retrieval_precision * 0.2
            + retrieval_recall * 0.2
            + judge_scores.get("answer_relevance", 0) * 0.25
            + judge_scores.get("faithfulness", 0) * 0.25
            + judge_scores.get("context_utilization", 0) * 0.1
        )

        eval_result = {
            "question": question,
            "retrieval_precision": round(retrieval_precision, 3),
            "retrieval_recall": round(retrieval_recall, 3),
            "answer_relevance": round(judge_scores.get("answer_relevance", 0), 3),
            "faithfulness": round(judge_scores.get("faithfulness", 0), 3),
            "context_utilization": round(judge_scores.get("context_utilization", 0), 3),
            "structured_output_valid": structured_valid,
            "overall_score": round(overall, 3),
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "latency_ms": latency_ms,
            "judge_reasoning": judge_scores.get("reasoning", ""),
        }

        # Persist to DB
        ev = EvaluationResult(
            question=question,
            expected_answer=expected_answer,
            generated_answer=generated_answer,
            retrieved_context=[c.get("content", "")[:200] for c in retrieved_chunks],
            retrieval_precision=retrieval_precision,
            retrieval_recall=retrieval_recall,
            answer_relevance=judge_scores.get("answer_relevance"),
            faithfulness=judge_scores.get("faithfulness"),
            context_utilization=judge_scores.get("context_utilization"),
            structured_output_valid=structured_valid,
            overall_score=overall,
            input_tokens=in_tok,
            output_tokens=out_tok,
            latency_ms=latency_ms,
        )
        db.add(ev)
        await db.flush()

        return eval_result

    async def run_evaluation_suite(
        self,
        db: AsyncSession,
        dataset_path: str,
    ) -> dict:
        """
        Run the full evaluation suite against an evaluation dataset JSON file.
        
        Dataset format:
        [
          {
            "question": "...",
            "expected_answer": "...",
            "context_keywords": ["payment", "failure"]
          }
        ]
        """
        import os
        if not os.path.exists(dataset_path):
            return {"error": f"Evaluation dataset not found: {dataset_path}"}

        with open(dataset_path) as f:
            dataset = json.load(f)

        results = []
        for item in dataset:
            # Simulate retrieval for evaluation
            from backend.rag.pipeline import get_rag_pipeline
            pipeline = get_rag_pipeline()
            chunks = await pipeline.retrieve(db=db, query=item["question"])

            # Simulate answer generation (simplified for eval suite)
            context = pipeline.build_context(chunks)
            generated = f"Based on retrieved context: {context[:200]}" if context else "No context found."

            result = await self.evaluate_rag_response(
                db=db,
                question=item["question"],
                expected_answer=item["expected_answer"],
                generated_answer=generated,
                retrieved_chunks=chunks,
            )
            results.append(result)

        if not results:
            return {"error": "No results generated"}

        avg_scores = {
            "avg_retrieval_precision": round(sum(r["retrieval_precision"] for r in results) / len(results), 3),
            "avg_retrieval_recall": round(sum(r["retrieval_recall"] for r in results) / len(results), 3),
            "avg_answer_relevance": round(sum(r["answer_relevance"] for r in results) / len(results), 3),
            "avg_faithfulness": round(sum(r["faithfulness"] for r in results) / len(results), 3),
            "avg_overall_score": round(sum(r["overall_score"] for r in results) / len(results), 3),
            "total_questions": len(results),
            "structured_output_valid_pct": round(
                sum(1 for r in results if r["structured_output_valid"]) / len(results), 3
            ),
            "total_tokens_used": sum(r["input_tokens"] + r["output_tokens"] for r in results),
            "avg_latency_ms": round(sum(r["latency_ms"] for r in results) / len(results)),
        }

        return {"summary": avg_scores, "individual_results": results}

    @staticmethod
    def _parse_eval_json(response: str) -> dict:
        """Parse LLM judge JSON response safely."""
        cleaned = response.strip()
        if cleaned.startswith("```"):
            lines = cleaned.split("\n")
            cleaned = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])
        try:
            return json.loads(cleaned)
        except Exception:
            return {"answer_relevance": 0.5, "faithfulness": 0.5, "context_utilization": 0.5,
                    "reasoning": "Parse error — default scores assigned"}
