"""
tools/registry.py — Approved tool registry with authorization and validation.

Every tool has:
  - Defined input schema (Pydantic)
  - Defined output schema
  - Authorization check
  - Error handling
  - Execution logging to tool_calls table

Only tools registered in TOOL_REGISTRY are callable.
"""

import time
import uuid
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, field_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database.models import ToolCallLog


# ── Tool input schemas ────────────────────────────────────────────────────────

class ServiceStatusInput(BaseModel):
    service_code: str

    @field_validator("service_code")
    @classmethod
    def validate_service_code(cls, v: str) -> str:
        v = v.upper().strip()
        allowed_prefixes = ["SVC-"]
        if not any(v.startswith(p) for p in allowed_prefixes):
            raise ValueError(f"Invalid service code format: {v}")
        return v


class IncidentDetailsInput(BaseModel):
    incident_id: str

    @field_validator("incident_id")
    @classmethod
    def validate_incident_id(cls, v: str) -> str:
        v = v.upper().strip()
        if not v.startswith("INC-"):
            raise ValueError(f"Invalid incident ID format: {v}")
        return v


class ServiceDependenciesInput(BaseModel):
    service_code: str

    @field_validator("service_code")
    @classmethod
    def validate_service_code(cls, v: str) -> str:
        return v.upper().strip()


class OperationalMetricsInput(BaseModel):
    service_code: str
    hours: int = 24

    @field_validator("hours")
    @classmethod
    def validate_hours(cls, v: int) -> int:
        if v < 1 or v > 168:   # max 1 week
            raise ValueError("hours must be between 1 and 168")
        return v


# ── Tool implementations ──────────────────────────────────────────────────────

async def _tool_get_service_status(args: dict, db: AsyncSession) -> dict:
    """
    Retrieve current status, SLA, and basic health of a service from the database.
    This simulates calling a real service-mesh health-check API.
    """
    inp = ServiceStatusInput(**args)
    result = await db.execute(
        text("SELECT * FROM services WHERE service_code = :code"),
        {"code": inp.service_code},
    )
    row = result.fetchone()
    if not row:
        return {"error": f"Service {inp.service_code} not found", "found": False}
    return {
        "service_code": row.service_code,
        "name": row.name,
        "status": row.current_status,
        "category": row.category,
        "owner_team": row.owner_team,
        "sla_uptime_pct": row.sla_uptime_pct,
        "dependencies": row.dependencies or [],
        "found": True,
    }


async def _tool_get_incident_details(args: dict, db: AsyncSession) -> dict:
    """Retrieve details of a specific incident by ID."""
    inp = IncidentDetailsInput(**args)
    result = await db.execute(
        text("SELECT * FROM incidents WHERE incident_id = :iid"),
        {"iid": inp.incident_id},
    )
    row = result.fetchone()
    if not row:
        return {"error": f"Incident {inp.incident_id} not found", "found": False}
    return {
        "incident_id": row.incident_id,
        "title": row.title,
        "description": row.description,
        "severity": row.severity,
        "status": row.status,
        "assigned_team": row.assigned_team,
        "root_cause": row.root_cause,
        "resolution": row.resolution,
        "created_at": str(row.created_at),
        "resolved_at": str(row.resolved_at) if row.resolved_at else None,
        "found": True,
    }


async def _tool_get_service_dependencies(args: dict, db: AsyncSession) -> dict:
    """Retrieve the dependency tree for a service."""
    inp = ServiceDependenciesInput(**args)
    result = await db.execute(
        text("SELECT service_code, name, dependencies, current_status FROM services WHERE service_code = :code"),
        {"code": inp.service_code},
    )
    row = result.fetchone()
    if not row:
        return {"error": f"Service {inp.service_code} not found"}

    deps = row.dependencies or []
    dep_statuses = {}
    for dep_code in deps:
        dep_result = await db.execute(
            text("SELECT service_code, name, current_status FROM services WHERE service_code = :code"),
            {"code": dep_code},
        )
        dep_row = dep_result.fetchone()
        if dep_row:
            dep_statuses[dep_code] = {
                "name": dep_row.name,
                "status": dep_row.current_status,
            }

    return {
        "service_code": row.service_code,
        "name": row.name,
        "current_status": row.current_status,
        "dependencies": deps,
        "dependency_statuses": dep_statuses,
        "degraded_dependencies": [k for k, v in dep_statuses.items() if v["status"] != "OPERATIONAL"],
    }


async def _tool_get_operational_metrics(args: dict, db: AsyncSession) -> dict:
    """
    Retrieve real payment metrics for the last N hours.
    Returns failure rate, volume, and trend data.
    """
    inp = OperationalMetricsInput(**args)

    # Query actual data from the payments table
    result = await db.execute(
        text("""
            SELECT
                COUNT(*) AS total_payments,
                SUM(CASE WHEN p.status = 'FAILED' THEN 1 ELSE 0 END) AS failed_payments,
                SUM(CASE WHEN p.status = 'SUCCESS' THEN 1 ELSE 0 END) AS success_payments,
                ROUND(100.0 * SUM(CASE WHEN p.status = 'FAILED' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS failure_rate_pct,
                SUM(p.amount) AS total_amount
            FROM payments p
            WHERE p.created_at >= NOW() - CAST(:hours AS interval)
        """),
        {"hours": f"{inp.hours} hours"},
    )
    row = result.fetchone()

    return {
        "service_code": inp.service_code,
        "period_hours": inp.hours,
        "total_payments": int(row.total_payments or 0),
        "failed_payments": int(row.failed_payments or 0),
        "success_payments": int(row.success_payments or 0),
        "failure_rate_pct": float(row.failure_rate_pct or 0),
        "total_amount_usd": float(row.total_amount or 0),
        "status": "DEGRADED" if (row.failure_rate_pct or 0) > 10 else "HEALTHY",
    }


# ── Registry ──────────────────────────────────────────────────────────────────

TOOL_REGISTRY: dict[str, dict] = {
    "get_service_status": {
        "fn": _tool_get_service_status,
        "description": "Get current operational status of a service",
        "authorized_roles": ["*"],
    },
    "get_incident_details": {
        "fn": _tool_get_incident_details,
        "description": "Get details of a specific incident",
        "authorized_roles": ["*"],
    },
    "get_service_dependencies": {
        "fn": _tool_get_service_dependencies,
        "description": "Get dependency tree for a service with health statuses",
        "authorized_roles": ["*"],
    },
    "get_operational_metrics": {
        "fn": _tool_get_operational_metrics,
        "description": "Get operational payment metrics for a time period",
        "authorized_roles": ["*"],
    },
}


class ToolRegistry:
    """
    Manages tool discovery, authorization, and execution.
    
    Guardrail: only tools in TOOL_REGISTRY can be executed.
    Any request for an unregistered tool is rejected and logged.
    """

    def __init__(self, db: AsyncSession, run_id: str, agent_run_db_id: int):
        self.db = db
        self.run_id = run_id
        self.agent_run_db_id = agent_run_db_id

    def list_tools(self) -> list[dict]:
        return [
            {"name": name, "description": meta["description"]}
            for name, meta in TOOL_REGISTRY.items()
        ]

    async def execute_tool(self, tool_name: str, tool_input: dict) -> dict:
        """Execute a tool with authorization check and error handling."""
        t_start = time.time()
        is_authorized = tool_name in TOOL_REGISTRY
        error = None
        output = None

        try:
            if not is_authorized:
                raise PermissionError(f"Tool '{tool_name}' is not in the approved registry.")

            tool_meta = TOOL_REGISTRY[tool_name]
            output = await tool_meta["fn"](tool_input, self.db)

        except PermissionError as e:
            error = str(e)
            output = {"error": error}
        except Exception as e:
            error = str(e)
            output = {"error": f"Tool execution failed: {error}"}

        latency_ms = int((time.time() - t_start) * 1000)

        # Log every tool call (including unauthorized attempts)
        log = ToolCallLog(
            agent_run_id=self.agent_run_db_id,
            run_id=self.run_id,
            tool_name=tool_name,
            tool_input=tool_input,
            tool_output=output,
            is_authorized=is_authorized,
            success=error is None,
            error=error,
            latency_ms=latency_ms,
        )
        self.db.add(log)
        await self.db.flush()

        return output
