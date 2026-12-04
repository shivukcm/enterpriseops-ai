"""
monitoring/tracker.py — MonitoringTracker records every observable event.

Each LLM call, retrieval, tool call, agent start/end, and error is logged
as a MonitoringEvent row so the developer can trace an entire AI request.
"""

import time
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.models import AgentRun, MonitoringEvent


class MonitoringTracker:
    """
    Lightweight tracker passed between agents and the pipeline.

    It records events to the `monitoring_events` table and accumulates
    token/cost totals that are written to `agent_runs` on completion.
    """

    def __init__(self, run_id: str, agent_run_db_id: Optional[int] = None):
        self.run_id = run_id
        self.agent_run_db_id = agent_run_db_id
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_latency_ms = 0

    async def log_event(
        self,
        db: AsyncSession,
        event_type: str,
        agent_name: str,
        input_summary: str = "",
        output_summary: str = "",
        input_tokens: int = 0,
        output_tokens: int = 0,
        latency_ms: int = 0,
        model_used: str = "",
        metadata: Optional[dict] = None,
        error: Optional[str] = None,
    ) -> None:
        """Persist a monitoring event row."""
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.total_latency_ms += latency_ms

        event = MonitoringEvent(
            agent_run_id=self.agent_run_db_id,
            run_id=self.run_id,
            event_type=event_type,
            agent_name=agent_name,
            input_summary=input_summary[:500],
            output_summary=output_summary[:500],
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms,
            model_used=model_used,
            event_metadata=metadata or {},
            error=error,
        )
        db.add(event)
        # We do NOT commit here — the caller controls the transaction
        await db.flush()

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate USD cost using configured per-1k-token rates."""
        from backend.config import settings
        input_cost = (input_tokens / 1000) * settings.cost_per_1k_input_tokens
        output_cost = (output_tokens / 1000) * settings.cost_per_1k_output_tokens
        return round(input_cost + output_cost, 6)

    @property
    def total_tokens(self) -> int:
        return self.total_input_tokens + self.total_output_tokens

    @property
    def total_cost(self) -> float:
        return self.estimate_cost(self.total_input_tokens, self.total_output_tokens)
