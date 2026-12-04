"""
backend/agents/supervisor/ — Supervisor Agent for NexusAI.

Responsibilities:
  1. Parse user intent and classify task type.
  2. Synthesize dynamic multi-agent execution plans.
  3. Coordinate agent transitions and manage workflow state.
"""

from backend.agents.supervisor.agent import SupervisorAgent
from backend.agents.supervisor.prompts import SUPERVISOR_SYSTEM_PROMPT, SUPERVISOR_PLAN_PROMPT

__all__ = ["SupervisorAgent", "SUPERVISOR_SYSTEM_PROMPT", "SUPERVISOR_PLAN_PROMPT"]
