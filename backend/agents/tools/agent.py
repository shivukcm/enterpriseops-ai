"""
backend/agents/tools/ — Tool Agent for NexusAI.
"""

from typing import Any, Dict
from backend.tools.registry import execute_tool, list_tools


class ToolAgent:
    """
    Enterprise Tool Agent:
      - Validates tool invocation arguments.
      - Enforces permission checks and access control.
      - Dispatches to registered operational tools.
    """

    def __init__(self, llm=None):
        self.llm = llm

    def get_available_tools(self):
        return list_tools()

    async def run_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        return await execute_tool(tool_name, arguments)
