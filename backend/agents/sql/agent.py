"""
backend/agents/sql/ — SQL / Business Intelligence Agent for NexusAI.
"""

from typing import Any, Dict, List
import logging
from sqlalchemy import text
from backend.guardrails.engine import GuardrailEngine

logger = logging.getLogger(__name__)


class SQLAgent:
    """
    Business Intelligence Agent:
      - Converts natural language queries into safe analytical SQL.
      - Enforces strict read-only AST allowlists via GuardrailEngine.
      - Executes queries against PostgreSQL.
    """

    def __init__(self, llm=None):
        self.llm = llm
        self.guardrail = GuardrailEngine()

    async def execute_query(self, db, sql_query: str) -> List[Dict[str, Any]]:
        is_safe, reason = self.guardrail.check_sql(sql_query)
        if not is_safe:
            raise ValueError(f"SQL Guardrail Violation: {reason}")
        result = await db.execute(text(sql_query))
        return [dict(row._mapping) for row in result.fetchall()]
