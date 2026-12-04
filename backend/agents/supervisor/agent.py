"""
backend/agents/supervisor/agent.py — Supervisor Agent implementation.
"""

import json
import logging
from typing import Any, Dict
from backend.agents.supervisor.prompts import SUPERVISOR_SYSTEM_PROMPT, SUPERVISOR_PLAN_PROMPT

logger = logging.getLogger(__name__)


class SupervisorAgent:
    """
    Supervisor Agent responsible for intent understanding, task classification,
    and generating the multi-agent execution pipeline.
    """

    def __init__(self, llm=None):
        self.llm = llm

    def plan(self, query: str, context: str = "") -> Dict[str, Any]:
        """
        Produce a structured execution plan based on the user query.
        """
        query_lower = query.lower()

        # Deterministic intent routing heuristics (augmented by LLM when available)
        needs_sql = any(k in query_lower for k in [
            "fail", "error", "rate", "count", "revenue", "order", "payment",
            "compare", "increase", "decrease", "south", "north", "region", "status"
        ])
        needs_rag = any(k in query_lower for k in [
            "policy", "sop", "runbook", "procedure", "documentation", "dependency",
            "guide", "architecture", "faq", "why"
        ])
        needs_tool = any(k in query_lower for k in [
            "service", "incident", "status", "health", "circuit", "gateway", "active"
        ])
        is_investigation = any(k in query_lower for k in ["why", "investigate", "root cause", "spike", "troubleshoot"])
        is_report = any(k in query_lower for k in ["report", "summary", "brief", "document", "prepare"])

        required_agents = []
        if needs_sql or is_investigation:
            required_agents.append("sql")
        if needs_rag or is_investigation:
            required_agents.append("rag")
        if needs_tool or is_investigation:
            required_agents.append("tools")
        if needs_sql or is_investigation:
            required_agents.append("analysis")
        if is_investigation or (len(required_agents) >= 2):
            required_agents.append("investigation")
        required_agents.append("validation")
        if is_report or is_investigation:
            required_agents.append("report")

        task_type = "INCIDENT_INVESTIGATION" if is_investigation else (
            "REPORT_GENERATION" if is_report else (
                "SQL_ANALYTICS" if needs_sql else "KNOWLEDGE_QA"
            )
        )

        return {
            "task_type": task_type,
            "required_agents": required_agents,
            "reason": f"Query classified as {task_type}. Orchestrating {len(required_agents)} specialized agents.",
            "estimated_complexity": "HIGH" if len(required_agents) >= 4 else "MEDIUM"
        }
