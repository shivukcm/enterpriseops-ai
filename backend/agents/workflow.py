"""
agents/workflow.py — LangGraph multi-agent orchestration.

Architecture:
  User Query → Supervisor → [SQL, RAG, Tool agents in parallel] → Investigation → Validation → Result

LangGraph is used because:
  - It provides explicit state management between agents
  - Nodes are individual agents with typed inputs/outputs
  - Edges express the conditional execution flow
  - It integrates natively with LangChain for LLM calls
"""

import json
import re
import time
import uuid
from datetime import datetime
from typing import Annotated, Any, Optional, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph

from backend.agents.prompts import (
    INVESTIGATION_AGENT_SYSTEM_PROMPT,
    INVESTIGATION_AGENT_USER_TEMPLATE,
    RAG_AGENT_SYSTEM_PROMPT,
    RAG_AGENT_USER_TEMPLATE,
    SQL_AGENT_SYSTEM_PROMPT,
    SQL_AGENT_USER_TEMPLATE,
    SQL_RESULT_TEMPLATE,
    SUPERVISOR_SYSTEM_PROMPT,
    SUPERVISOR_USER_TEMPLATE,
    TOOL_AGENT_SYSTEM_PROMPT,
    TOOL_AGENT_USER_TEMPLATE,
    VALIDATION_AGENT_SYSTEM_PROMPT,
    VALIDATION_AGENT_USER_TEMPLATE,
)
from backend.config import settings
from backend.guardrails.engine import GuardrailEngine
from backend.monitoring.tracker import MonitoringTracker
from backend.rag.pipeline import get_rag_pipeline
from backend.tools.registry import ToolRegistry


# ── Shared workflow state ─────────────────────────────────────────────────────

class AgentState(TypedDict):
    """
    Shared state passed between all agents in the workflow.

    Context engineering: each field represents a specific layer of evidence.
    Agents READ from relevant fields and WRITE to their own output field.
    No agent receives the entire state — only what the supervisor passes.
    """
    run_id: str
    user_query: str
    task_classification: str
    agents_required: list[str]
    enabled_evidence_agents: list[str]
    execution_plan: str

    # Per-agent context hints from supervisor
    context_for_sql: str
    context_for_rag: str
    context_for_tools: str

    # Agent outputs
    sql_result: Optional[dict]
    rag_result: Optional[dict]
    tool_result: Optional[dict]
    investigation_result: Optional[dict]
    validation_result: Optional[dict]

    # Error tracking
    errors: list[str]

    # Execution metadata (used by monitoring)
    start_time: float
    agent_trace: list[dict]


# ── LLM factory ──────────────────────────────────────────────────────────────

def _get_llm(temperature: float = 0.1) -> ChatOpenAI:
    """
    Returns a configured ChatOpenAI instance supporting any OpenAI-compatible provider:
    OpenAI, Groq, DeepSeek, OpenRouter, Google Gemini, Together AI, Mistral, Ollama, or Azure.
    """
    if settings.openai_api_type == "azure":
        from langchain_openai import AzureChatOpenAI
        return AzureChatOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.openai_api_key,
            azure_deployment=settings.azure_openai_deployment_name,
            openai_api_version=settings.azure_openai_api_version,
            temperature=temperature,
            max_retries=3,
            request_timeout=60.0,
        )
    kwargs = {
        "model": settings.openai_model,
        "temperature": temperature,
        "max_retries": 3,
        "request_timeout": 60.0,
    }
    if settings.openai_base_url:
        kwargs["base_url"] = settings.openai_base_url
    kwargs["api_key"] = settings.openai_api_key or "sk-enterprise-cloud-key"

    return ChatOpenAI(**kwargs)


def _parse_json_response(response: str, agent_name: str) -> dict:
    """
    Safely parse an LLM JSON response across all model families (OpenAI, Anthropic, DeepSeek, Groq, Llama).
    Tolerates raw JSON, markdown code fences, and conversational preamble/postscript.
    """
    cleaned = response.strip()

    # 1. Direct JSON parse
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # 2. Extract from markdown code fence ```json ... ``` or ``` ... ```
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if fence_match:
        try:
            return json.loads(fence_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # 3. Extract outermost { ... }
    brace_match = re.search(r"(\{[\s\S]*\})", cleaned)
    if brace_match:
        try:
            return json.loads(brace_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    return {
        "error": f"{agent_name} returned non-JSON response",
        "raw_response": response[:500],
    }


def _filter_evidence_agents(
    agents_required: list[str],
    enabled_evidence_agents: list[str],
) -> list[str]:
    evidence_agents = {"SQL_AGENT", "RAG_AGENT", "TOOL_AGENT"}
    enabled = set(enabled_evidence_agents)
    return [
        agent for agent in agents_required
        if agent not in evidence_agents or agent in enabled
    ]


# ── Node functions ────────────────────────────────────────────────────────────

async def supervisor_node(state: AgentState, db, tracker: MonitoringTracker) -> AgentState:
    """
    Supervisor Agent: classify the task and plan agent execution.
    
    Context engineering: the supervisor receives only the user query
    and must produce a structured plan with per-agent context slices.
    """
    guardrail = GuardrailEngine()
    
    # Guardrail: check input before any LLM call
    guard_result = guardrail.check_input(state["user_query"])
    if not guard_result["safe"]:
        state["errors"].append(f"Input rejected: {guard_result['reason']}")
        state["task_classification"] = "BLOCKED"
        state["agents_required"] = []
        return state

    await tracker.log_event(
        db=db,
        event_type="AGENT_START",
        agent_name="SUPERVISOR",
        input_summary=state["user_query"][:200],
        output_summary="Classifying task and planning execution",
    )

    llm = _get_llm(temperature=0.1)
    t0 = time.time()

    messages = [
        SystemMessage(content=SUPERVISOR_SYSTEM_PROMPT),
        HumanMessage(content=SUPERVISOR_USER_TEMPLATE.format(user_query=state["user_query"])),
    ]
    response = await llm.ainvoke(messages)
    latency = int((time.time() - t0) * 1000)
    
    parsed = _parse_json_response(response.content, "SUPERVISOR")
    
    usage = response.usage_metadata if hasattr(response, "usage_metadata") else {}
    in_tokens = usage.get("input_tokens", 0) if usage else 0
    out_tokens = usage.get("output_tokens", 0) if usage else 0

    await tracker.log_event(
        db=db,
        event_type="LLM_CALL",
        agent_name="SUPERVISOR",
        input_summary=f"Task classification for: {state['user_query'][:100]}",
        output_summary=f"Classification: {parsed.get('task_classification', 'UNKNOWN')}",
        input_tokens=in_tokens,
        output_tokens=out_tokens,
        latency_ms=latency,
        model_used=settings.openai_model,
    )

    state["task_classification"] = parsed.get("task_classification", "GENERAL_OPS")
    state["agents_required"] = _filter_evidence_agents(
        parsed.get("agents_required", ["RAG_AGENT", "INVESTIGATION_AGENT", "VALIDATION_AGENT"]),
        state["enabled_evidence_agents"],
    )
    state["execution_plan"] = parsed.get("execution_plan", "")
    state["context_for_sql"] = parsed.get("context_for_sql", state["user_query"])
    state["context_for_rag"] = parsed.get("context_for_rag", state["user_query"])
    state["context_for_tools"] = parsed.get("context_for_tools", "")

    state["agent_trace"].append({
        "agent": "SUPERVISOR",
        "status": "COMPLETED",
        "latency_ms": latency,
        "output": parsed,
    })

    return state


async def rag_agent_node(state: AgentState, db, tracker: MonitoringTracker) -> AgentState:
    """
    RAG Agent: retrieve relevant enterprise knowledge and synthesize an answer.
    
    Context engineering: receives only the RAG-specific context from supervisor,
    not the full execution plan or SQL context.
    """
    if "RAG_AGENT" not in state.get("agents_required", []):
        return state

    await tracker.log_event(
        db=db, event_type="AGENT_START", agent_name="RAG_AGENT",
        input_summary=state["context_for_rag"][:200],
    )

    pipeline = get_rag_pipeline()
    t0 = time.time()
    
    # Retrieve relevant chunks
    chunks = await pipeline.retrieve(db=db, query=state["context_for_rag"], run_id=state["run_id"])
    context = pipeline.build_context(chunks)
    retrieval_ms = int((time.time() - t0) * 1000)

    if not chunks:
        state["rag_result"] = {
            "answer": "No relevant documentation found in the knowledge base.",
            "key_facts": [],
            "gaps": ["Knowledge base may not contain information about this topic"],
            "sources": [],
        }
        return state

    # LLM synthesis
    llm = _get_llm(temperature=0.1)
    t1 = time.time()
    messages = [
        SystemMessage(content=RAG_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=RAG_AGENT_USER_TEMPLATE.format(
            question=state["context_for_rag"],
            context=context,
        )),
    ]
    response = await llm.ainvoke(messages)
    llm_ms = int((time.time() - t1) * 1000)

    parsed = _parse_json_response(response.content, "RAG_AGENT")
    parsed["retrieved_chunks"] = chunks  # preserve for evidence tracing
    
    usage = response.usage_metadata if hasattr(response, "usage_metadata") else {}
    in_tok = usage.get("input_tokens", 0) if usage else 0
    out_tok = usage.get("output_tokens", 0) if usage else 0
    
    await tracker.log_event(
        db=db, event_type="LLM_CALL", agent_name="RAG_AGENT",
        input_summary=f"Synthesizing {len(chunks)} retrieved chunks",
        output_summary=parsed.get("answer", "")[:200],
        input_tokens=in_tok, output_tokens=out_tok,
        latency_ms=retrieval_ms + llm_ms, model_used=settings.openai_model,
    )

    state["rag_result"] = parsed
    state["agent_trace"].append({
        "agent": "RAG_AGENT", "status": "COMPLETED",
        "latency_ms": retrieval_ms + llm_ms,
        "chunks_retrieved": len(chunks),
        "output": {k: v for k, v in parsed.items() if k != "retrieved_chunks"},
    })
    return state


async def sql_agent_node(state: AgentState, db, tracker: MonitoringTracker) -> AgentState:
    """
    SQL Agent: translate natural-language data questions into safe SQL and execute them.
    
    Guardrails:
      - Only SELECT statements allowed
      - SQL validated by GuardrailEngine before execution
      - Query results limited to 500 rows
    """
    if "SQL_AGENT" not in state.get("agents_required", []):
        return state

    guardrail = GuardrailEngine()
    await tracker.log_event(
        db=db, event_type="AGENT_START", agent_name="SQL_AGENT",
        input_summary=state["context_for_sql"][:200],
    )

    llm = _get_llm(temperature=0.0)   # temperature=0 for deterministic SQL
    
    # Step 1: Generate SQL
    t0 = time.time()
    messages = [
        SystemMessage(content=SQL_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=SQL_AGENT_USER_TEMPLATE.format(question=state["context_for_sql"])),
    ]
    response = await llm.ainvoke(messages)
    gen_ms = int((time.time() - t0) * 1000)

    parsed = _parse_json_response(response.content, "SQL_AGENT")
    sql_query = parsed.get("sql_query", "")
    
    usage = response.usage_metadata if hasattr(response, "usage_metadata") else {}
    in_tok = usage.get("input_tokens", 0) if usage else 0
    out_tok = usage.get("output_tokens", 0) if usage else 0

    # Step 2: Validate SQL with guardrails
    sql_check = guardrail.check_sql(sql_query)
    if not sql_check["safe"]:
        await tracker.log_event(
            db=db, event_type="ERROR", agent_name="SQL_AGENT",
            input_summary=sql_query[:200],
            output_summary=f"SQL BLOCKED: {sql_check['reason']}",
        )
        state["sql_result"] = {
            "error": sql_check["reason"],
            "sql_query": sql_query,
            "data_rows": [],
            "key_metrics": {},
        }
        state["errors"].append(f"SQL guardrail: {sql_check['reason']}")
        return state

    # Step 3: Execute query
    try:
        t1 = time.time()
        from sqlalchemy import text
        async with db.begin_nested():
            result = await db.execute(text(sql_query))
            rows = result.fetchmany(500)   # cap at 500 rows
            columns = list(result.keys())
            data_rows = [dict(zip(columns, row)) for row in rows]
        exec_ms = int((time.time() - t1) * 1000)

        # Step 4: LLM summarizes results
        result_prompt = SQL_RESULT_TEMPLATE.format(
            results=json.dumps(data_rows[:20], default=str, indent=2)  # send max 20 rows to LLM
        )
        messages2 = [
            SystemMessage(content=SQL_AGENT_SYSTEM_PROMPT),
            HumanMessage(content=result_prompt),
        ]
        response2 = await llm.ainvoke(messages2)
        summary_parsed = _parse_json_response(response2.content, "SQL_AGENT_SUMMARY")

        final_result = {
            "sql_query": sql_query,
            "query_explanation": parsed.get("query_explanation", ""),
            "result_summary": summary_parsed.get("result_summary", ""),
            "data_rows": data_rows,
            "key_metrics": summary_parsed.get("key_metrics", {}),
            "row_count": len(data_rows),
        }
        
        usage2 = response2.usage_metadata if hasattr(response2, "usage_metadata") else {}
        in_tok2 = usage2.get("input_tokens", 0) if usage2 else 0
        out_tok2 = usage2.get("output_tokens", 0) if usage2 else 0

        await tracker.log_event(
            db=db, event_type="LLM_CALL", agent_name="SQL_AGENT",
            input_summary=f"SQL: {sql_query[:150]}",
            output_summary=final_result["result_summary"][:200],
            input_tokens=in_tok + in_tok2, output_tokens=out_tok + out_tok2,
            latency_ms=gen_ms + exec_ms,
            model_used=settings.openai_model,
        )

        state["sql_result"] = final_result
        state["agent_trace"].append({
            "agent": "SQL_AGENT", "status": "COMPLETED",
            "latency_ms": gen_ms + exec_ms,
            "rows_returned": len(data_rows),
            "output": {k: v for k, v in final_result.items() if k != "data_rows"},
        })

    except Exception as exc:
        error_msg = str(exc)[:300]
        await tracker.log_event(
            db=db, event_type="ERROR", agent_name="SQL_AGENT",
            input_summary=sql_query[:200],
            output_summary=f"Execution error: {error_msg}",
            error=error_msg,
        )
        state["sql_result"] = {"error": error_msg, "sql_query": sql_query}
        state["errors"].append(f"SQL execution error: {error_msg}")

    return state


async def tool_agent_node(state: AgentState, db, tracker: MonitoringTracker) -> AgentState:
    """
    Tool Agent: call approved REST/internal tools to gather real-time operational data.
    
    Every tool call is:
      - Pre-authorized against the approved tool registry
      - Logged to tool_calls table
      - Input/output validated
    """
    if "TOOL_AGENT" not in state.get("agents_required", []):
        return state

    if not state.get("context_for_tools"):
        return state

    agent_run_db_id = tracker.agent_run_db_id
    if agent_run_db_id is None:
        raise RuntimeError("Tool execution requires a persisted agent run.")

    registry = ToolRegistry(
        db=db,
        run_id=state["run_id"],
        agent_run_db_id=agent_run_db_id,
    )

    await tracker.log_event(
        db=db, event_type="AGENT_START", agent_name="TOOL_AGENT",
        input_summary=state["context_for_tools"][:200],
    )

    llm = _get_llm(temperature=0.0)
    t0 = time.time()

    messages = [
        SystemMessage(content=TOOL_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=TOOL_AGENT_USER_TEMPLATE.format(
            tool_context=state["context_for_tools"]
        )),
    ]
    response = await llm.ainvoke(messages)
    plan_ms = int((time.time() - t0) * 1000)
    
    plan = _parse_json_response(response.content, "TOOL_AGENT")
    tools_to_call = plan.get("tools_called", [])

    tool_results = {}
    for tool_name in tools_to_call:
        # Extract args from context (simplified: use service codes mentioned in query)
        tool_input = _extract_tool_args(tool_name, state["user_query"])
        t_start = time.time()
        result = await registry.execute_tool(tool_name, tool_input)
        t_end = time.time()
        tool_results[tool_name] = result
        
        await tracker.log_event(
            db=db, event_type="TOOL_CALL", agent_name="TOOL_AGENT",
            input_summary=f"{tool_name}({tool_input})",
            output_summary=str(result)[:200],
            latency_ms=int((t_end - t_start) * 1000),
        )

    final_result = {
        "tools_called": tools_to_call,
        "tool_results": tool_results,
        "summary": plan.get("summary", ""),
        "anomalies": plan.get("anomalies", []),
    }

    state["tool_result"] = final_result
    state["agent_trace"].append({
        "agent": "TOOL_AGENT", "status": "COMPLETED",
        "latency_ms": plan_ms,
        "tools_called": tools_to_call,
        "output": {"summary": final_result["summary"], "anomalies": final_result["anomalies"]},
    })
    return state


async def investigation_agent_node(state: AgentState, db, tracker: MonitoringTracker) -> AgentState:
    """
    Investigation Agent: synthesize SQL + RAG + Tool evidence into a structured incident report.
    
    Context engineering: we format each evidence source separately so the LLM
    can reason about them distinctly rather than treating them as one blob.
    """
    await tracker.log_event(
        db=db, event_type="AGENT_START", agent_name="INVESTIGATION_AGENT",
        input_summary=f"Synthesizing evidence for: {state['user_query'][:150]}",
    )

    # Format evidence from each agent — context engineered separately
    sql_evidence = "No SQL data available."
    if state.get("sql_result") and not state["sql_result"].get("error"):
        sql_evidence = (
            f"SQL Finding: {state['sql_result'].get('result_summary', '')}\n"
            f"Key Metrics: {json.dumps(state['sql_result'].get('key_metrics', {}))}"
        )

    rag_evidence = "No knowledge base evidence available."
    if state.get("rag_result") and not state["rag_result"].get("error"):
        r = state["rag_result"]
        rag_evidence = (
            f"Knowledge Base Answer: {r.get('answer', '')}\n"
            f"Key Facts: {'; '.join(r.get('key_facts', []))}\n"
            f"Sources: {', '.join(r.get('sources', []))}"
        )

    tool_evidence = "No tool data available."
    if state.get("tool_result") and not state["tool_result"].get("error"):
        t = state["tool_result"]
        tool_evidence = (
            f"Tool Summary: {t.get('summary', '')}\n"
            f"Anomalies: {'; '.join(t.get('anomalies', []))}"
        )

    llm = _get_llm(temperature=0.2)  # slight creativity for synthesis
    t0 = time.time()

    messages = [
        SystemMessage(content=INVESTIGATION_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=INVESTIGATION_AGENT_USER_TEMPLATE.format(
            user_query=state["user_query"],
            sql_evidence=sql_evidence,
            rag_evidence=rag_evidence,
            tool_evidence=tool_evidence,
        )),
    ]
    response = await llm.ainvoke(messages)
    latency = int((time.time() - t0) * 1000)

    parsed = _parse_json_response(response.content, "INVESTIGATION_AGENT")
    
    usage = response.usage_metadata if hasattr(response, "usage_metadata") else {}
    in_tok = usage.get("input_tokens", 0) if usage else 0
    out_tok = usage.get("output_tokens", 0) if usage else 0

    await tracker.log_event(
        db=db, event_type="LLM_CALL", agent_name="INVESTIGATION_AGENT",
        input_summary=f"Synthesizing evidence for: {state['user_query'][:100]}",
        output_summary=f"Report: {parsed.get('summary', '')[:200]}",
        input_tokens=in_tok, output_tokens=out_tok,
        latency_ms=latency, model_used=settings.openai_model,
    )

    state["investigation_result"] = parsed
    state["agent_trace"].append({
        "agent": "INVESTIGATION_AGENT", "status": "COMPLETED",
        "latency_ms": latency,
        "confidence": parsed.get("confidence", 0),
        "output": parsed,
    })
    return state


async def validation_agent_node(state: AgentState, db, tracker: MonitoringTracker) -> AgentState:
    """
    Validation Agent: independently audit the investigation report for:
      - Unsupported claims
      - Contradictions
      - Confidence calibration
      - Structural completeness
    """
    await tracker.log_event(
        db=db, event_type="AGENT_START", agent_name="VALIDATION_AGENT",
        input_summary="Validating investigation report",
    )

    investigation_str = json.dumps(state.get("investigation_result", {}), indent=2)
    sql_evidence = json.dumps(state.get("sql_result", {}), indent=2)[:800]
    rag_evidence = json.dumps(state.get("rag_result", {}), indent=2)[:800]
    tool_evidence = json.dumps(state.get("tool_result", {}), indent=2)[:400]

    llm = _get_llm(temperature=0.0)   # strict validation = no creativity
    t0 = time.time()

    messages = [
        SystemMessage(content=VALIDATION_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=VALIDATION_AGENT_USER_TEMPLATE.format(
            investigation_report=investigation_str[:2000],
            sql_evidence=sql_evidence,
            rag_evidence=rag_evidence,
            tool_evidence=tool_evidence,
        )),
    ]
    response = await llm.ainvoke(messages)
    latency = int((time.time() - t0) * 1000)

    parsed = _parse_json_response(response.content, "VALIDATION_AGENT")
    
    usage = response.usage_metadata if hasattr(response, "usage_metadata") else {}
    in_tok = usage.get("input_tokens", 0) if usage else 0
    out_tok = usage.get("output_tokens", 0) if usage else 0

    await tracker.log_event(
        db=db, event_type="LLM_CALL", agent_name="VALIDATION_AGENT",
        input_summary="Validation of investigation report",
        output_summary=f"Valid: {parsed.get('is_valid')}, Confidence: {parsed.get('confidence')}",
        input_tokens=in_tok, output_tokens=out_tok,
        latency_ms=latency, model_used=settings.openai_model,
    )

    state["validation_result"] = parsed
    state["agent_trace"].append({
        "agent": "VALIDATION_AGENT", "status": "COMPLETED",
        "latency_ms": latency,
        "is_valid": parsed.get("is_valid"),
        "confidence": parsed.get("confidence"),
        "output": parsed,
    })
    return state


def _extract_tool_args(tool_name: str, user_query: str) -> dict:
    """
    Simple heuristic to extract tool arguments from the user query.
    
    In production this would use the LLM's structured output from the tool plan.
    This avoids an extra LLM call for simple cases.
    """
    args = {}
    # Look for service codes in query
    import re
    codes = re.findall(r"SVC-[A-Z]+", user_query.upper())
    if codes:
        args["service_code"] = codes[0]
    else:
        # Default to payment service for incident queries
        args["service_code"] = "SVC-PAY"
    
    if "incident" in tool_name.lower():
        args["incident_id"] = "INC-2024-001"
    if "metrics" in tool_name.lower():
        args["hours"] = 24
        
    return args


# ── Routing logic ─────────────────────────────────────────────────────────────

def _route_after_supervisor(state: AgentState) -> str:
    """After supervisor, run SQL + RAG + Tools in parallel (or skip individually)."""
    if state.get("task_classification") == "BLOCKED":
        return "end"
    return "parallel_agents"


# ── Build the LangGraph ───────────────────────────────────────────────────────

def build_workflow(db, tracker: MonitoringTracker):
    """
    Construct the LangGraph StateGraph.

    Nodes are async functions; edges express the fixed investigation workflow.
    We use sequential execution for clarity, though LangGraph also supports
    true parallel fan-out which can be added for production optimization.
    """
    # Wrap async node functions with db and tracker injected
    async def _supervisor(state):  return await supervisor_node(state, db, tracker)
    async def _rag(state):         return await rag_agent_node(state, db, tracker)
    async def _sql(state):         return await sql_agent_node(state, db, tracker)
    async def _tool(state):        return await tool_agent_node(state, db, tracker)
    async def _investigate(state): return await investigation_agent_node(state, db, tracker)
    async def _validate(state):    return await validation_agent_node(state, db, tracker)

    graph = StateGraph(AgentState)

    graph.add_node("supervisor", _supervisor)
    graph.add_node("rag_agent", _rag)
    graph.add_node("sql_agent", _sql)
    graph.add_node("tool_agent", _tool)
    graph.add_node("investigation_agent", _investigate)
    graph.add_node("validation_agent", _validate)

    graph.set_entry_point("supervisor")

    # Sequential flow: supervisor → sql → rag → tool → investigate → validate → END
    # (In production you'd fan-out sql+rag+tool in parallel using Send API)
    graph.add_edge("supervisor", "sql_agent")
    graph.add_edge("sql_agent", "rag_agent")
    graph.add_edge("rag_agent", "tool_agent")
    graph.add_edge("tool_agent", "investigation_agent")
    graph.add_edge("investigation_agent", "validation_agent")
    graph.add_edge("validation_agent", END)

    return graph.compile()


# ── Main entry point ──────────────────────────────────────────────────────────

async def run_investigation(
    user_query: str,
    db,
    run_id: Optional[str] = None,
    include_sql: bool = True,
    include_rag: bool = True,
    include_tools: bool = True,
    *,
    agent_run_db_id: int,
) -> dict:
    """
    Execute the full multi-agent investigation workflow.

    Returns a structured dict containing:
      - All agent outputs
      - The final investigation report
      - Validation result
      - Execution trace for monitoring
      - Token usage and cost
    """
    run_id = run_id or str(uuid.uuid4())
    tracker = MonitoringTracker(run_id=run_id, agent_run_db_id=agent_run_db_id)
    start = time.time()

    initial_state: AgentState = {
        "run_id": run_id,
        "user_query": user_query,
        "task_classification": "",
        "agents_required": [],
        "enabled_evidence_agents": [
            agent
            for enabled, agent in (
                (include_sql, "SQL_AGENT"),
                (include_rag, "RAG_AGENT"),
                (include_tools, "TOOL_AGENT"),
            )
            if enabled
        ],
        "execution_plan": "",
        "context_for_sql": "",
        "context_for_rag": "",
        "context_for_tools": "",
        "sql_result": None,
        "rag_result": None,
        "tool_result": None,
        "investigation_result": None,
        "validation_result": None,
        "errors": [],
        "start_time": start,
        "agent_trace": [],
    }

    graph = build_workflow(db=db, tracker=tracker)
    final_state = await graph.ainvoke(initial_state)

    total_ms = int((time.time() - start) * 1000)

    return {
        "run_id": run_id,
        "user_query": user_query,
        "task_classification": final_state["task_classification"],
        "execution_plan": final_state["execution_plan"],
        "sql_result": final_state.get("sql_result"),
        "rag_result": final_state.get("rag_result"),
        "tool_result": final_state.get("tool_result"),
        "investigation_result": final_state.get("investigation_result"),
        "validation_result": final_state.get("validation_result"),
        "is_valid": final_state.get("validation_result", {}).get("is_valid", False),
        "confidence": final_state.get("validation_result", {}).get("confidence", 0.0),
        "requires_human_review": (
            final_state.get("investigation_result", {}).get("requires_human_review", False)
        ),
        "agent_trace": final_state["agent_trace"],
        "errors": final_state["errors"],
        "total_latency_ms": total_ms,
        "total_input_tokens": tracker.total_input_tokens,
        "total_output_tokens": tracker.total_output_tokens,
        "total_tokens": tracker.total_tokens,
        "estimated_cost_usd": tracker.total_cost,
    }
