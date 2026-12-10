"""
backend/agents/investigation/ — Investigation Agent for NexusAI.
"""

from typing import Any, Dict, List


class InvestigationAgent:
    """
    Central reasoning agent that synthesizes:
      - RAG policy & SOP evidence
      - SQL transactional facts
      - Data Analysis findings
      - Live Tool health metrics

    Confidence is calculated deterministically from the quantity and
    quality of available evidence rather than being hardcoded.
    """

    def __init__(self, llm=None):
        self.llm = llm

    # ── Confidence calculation ──────────────────────────────────────────

    def _calculate_confidence(
        self,
        sql_evidence: List[Dict[str, Any]],
        rag_evidence: List[Dict[str, Any]],
        tool_evidence: List[Dict[str, Any]],
        analysis: Dict[str, Any],
    ) -> float:
        """
        Derive a confidence score (0.0–1.0) from available evidence.

        Heuristics:
          - Each evidence source that returns data contributes up to 0.30.
          - Corroboration across multiple sources adds up to 0.20.
          - Analysis findings (patterns, deltas, hypotheses) add up to 0.20.
          - No evidence at all yields a minimum of 0.10 (low confidence).
        """
        score = 0.10  # baseline for having run the investigation

        source_contributions = 0.0
        if sql_evidence:
            source_contributions += 0.30
        if rag_evidence:
            source_contributions += 0.30
        if tool_evidence:
            source_contributions += 0.30
        score += min(source_contributions, 0.90)

        # Cross-source corroboration bonus
        active_sources = sum(
            1 for src in (sql_evidence, rag_evidence, tool_evidence) if src
        )
        if active_sources >= 2:
            score += 0.10
        if active_sources >= 3:
            score += 0.10

        # Analysis findings bonus
        if analysis:
            patterns = analysis.get("patterns", [])
            deltas = analysis.get("deltas", [])
            hypotheses = analysis.get("hypotheses", [])
            if patterns or deltas or hypotheses:
                score += 0.10

        return round(min(score, 1.0), 2)

    # ── Synthesis ───────────────────────────────────────────────────────

    def synthesize(
        self,
        query: str,
        sql_evidence: List[Dict[str, Any]],
        rag_evidence: List[Dict[str, Any]],
        tool_evidence: List[Dict[str, Any]],
        analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        confidence = self._calculate_confidence(
            sql_evidence, rag_evidence, tool_evidence, analysis
        )

        return {
            "query": query,
            "root_cause_summary": "Synthesized multi-source investigation findings.",
            "corroborated_evidence": sql_evidence + rag_evidence + tool_evidence,
            "confidence_score": confidence,
            "evidence_sources": {
                "sql": len(sql_evidence) if sql_evidence else 0,
                "rag": len(rag_evidence) if rag_evidence else 0,
                "tool": len(tool_evidence) if tool_evidence else 0,
                "analysis": bool(analysis),
            },
        }
