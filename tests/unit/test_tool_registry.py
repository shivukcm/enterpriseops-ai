from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from backend.agents.workflow import _filter_evidence_agents
from backend.tools.registry import ToolRegistry, _tool_get_operational_metrics


@pytest.mark.asyncio
async def test_tool_call_log_uses_current_agent_run_id():
    db = MagicMock()
    db.execute = AsyncMock(
        return_value=SimpleNamespace(
            fetchone=lambda: SimpleNamespace(
                service_code="SVC-PAY",
                name="Payment Service",
                current_status="OPERATIONAL",
                category="PAYMENT",
                owner_team="Payments",
                sla_uptime_pct=99.9,
                dependencies=[],
            )
        )
    )
    db.flush = AsyncMock()
    registry = ToolRegistry(db, "run-123", agent_run_db_id=42)

    await registry.execute_tool("get_service_status", {"service_code": "SVC-PAY"})

    logged_call = db.add.call_args.args[0]
    assert logged_call.agent_run_id == 42
    assert logged_call.run_id == "run-123"


@pytest.mark.asyncio
async def test_operational_metrics_binds_interval_as_postgres_cast():
    db = MagicMock()
    db.execute = AsyncMock(
        return_value=SimpleNamespace(
            fetchone=lambda: SimpleNamespace(
                total_payments=10,
                failed_payments=2,
                success_payments=8,
                failure_rate_pct=20.0,
                total_amount=100.0,
            )
        )
    )

    result = await _tool_get_operational_metrics(
        {"service_code": "SVC-PAY", "hours": 24},
        db,
    )

    statement, params = db.execute.call_args.args
    assert "CAST(:hours AS interval)" in str(statement)
    assert params["hours"] == "24 hours"
    assert result["total_payments"] == 10


def test_agent_preferences_only_filter_evidence_agents():
    required = [
        "SQL_AGENT",
        "RAG_AGENT",
        "TOOL_AGENT",
        "INVESTIGATION_AGENT",
        "VALIDATION_AGENT",
    ]

    assert _filter_evidence_agents(required, ["RAG_AGENT"]) == [
        "RAG_AGENT",
        "INVESTIGATION_AGENT",
        "VALIDATION_AGENT",
    ]
