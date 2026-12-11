"""
api/routes.py — All FastAPI routers for EnterpriseOps AI.

Routers:
  /api/investigate — Multi-agent incident investigation
  /api/knowledge   — RAG / knowledge base management
  /api/sql         — SQL analysis
  /api/monitoring  — Execution traces and events
  /api/evaluation  — AI quality evaluation
  /api/cost        — Cost and token usage
  /health          — Health check
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.agents.workflow import run_investigation
from backend.api.schemas import (
    AgentRunDetail, AgentRunSummary, CostSummary, DocumentResponse,
    DocumentUploadRequest, EvalRunRequest, EvalSuiteResponse,
    HealthResponse, InvestigateRequest, InvestigateResponse,
    MonitoringEventResponse, RAGSearchRequest, RAGSearchResponse,
    RAGSearchResult, SQLAnalysisRequest, SQLAnalysisResponse,
)
from backend.config import settings
from backend.database.connection import get_db
from backend.database.models import (
    AgentRun, Document, DocumentChunk, EvaluationResult,
    MonitoringEvent, ToolCallLog,
)
from backend.evaluation.evaluator import AIEvaluator
from backend.guardrails.engine import GuardrailEngine
from backend.rag.pipeline import get_rag_pipeline


# ── Shared dependencies ───────────────────────────────────────────────────────

async def get_run_or_404(run_id: str, db: AsyncSession) -> AgentRun:
    result = await db.execute(select(AgentRun).where(AgentRun.run_id == run_id))
    run = result.scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    return run


# ── Health ────────────────────────────────────────────────────────────────────

health_router = APIRouter(tags=["Health"])


@health_router.get("/health", response_model=HealthResponse)
async def health_check(db: AsyncSession = Depends(get_db)):
    """Check application health, database connectivity, vector store, and active AI provider."""
    try:
        await db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"

    try:
        await db.execute(text("SELECT COUNT(*) FROM document_chunks WHERE embedding IS NOT NULL"))
        vector_status = "healthy"
    except Exception:
        vector_status = "unavailable"

    return HealthResponse(
        status="healthy" if db_status == "healthy" else "degraded",
        version=settings.app_version,
        database=db_status,
        vector_store=vector_status,
        provider=settings.provider_name,
        model=settings.nvidia_llm_model,
        embedding_model=settings.nvidia_embedding_model,
        embedding_dimensions=settings.embedding_dimensions,
        mode=settings.execution_mode,
        online_ready=True,
    )


# ── Investigation ─────────────────────────────────────────────────────────────

investigate_router = APIRouter(prefix="/api/investigate", tags=["Investigation"])


@investigate_router.post("", response_model=InvestigateResponse)
async def start_investigation(
    request: InvestigateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Start a multi-agent incident investigation.
    
    Orchestrates: Supervisor → SQL → RAG → Tool → Investigation → Validation
    """
    # Pre-flight guardrail
    guardrail = GuardrailEngine()
    check = guardrail.check_input(request.user_query)
    if not check["safe"]:
        raise HTTPException(status_code=400, detail=check["reason"])

    run_id = str(uuid.uuid4())

    # Create AgentRun DB record before starting workflow
    agent_run = AgentRun(
        run_id=run_id,
        user_query=request.user_query,
        status="RUNNING",
    )
    db.add(agent_run)
    await db.flush()

    try:
        result = await run_investigation(
            user_query=request.user_query,
            db=db,
            run_id=run_id,
            agent_run_db_id=agent_run.id,
            include_sql=request.include_sql,
            include_rag=request.include_rag,
            include_tools=request.include_tools,
        )

        # Update AgentRun with results
        agent_run.status = "COMPLETED" if result.get("is_valid") else "REVIEW"
        agent_run.task_classification = result.get("task_classification", "")
        agent_run.agents_executed = result.get("agent_trace", [])
        agent_run.final_report = result.get("investigation_result")
        agent_run.is_valid = result.get("is_valid")
        agent_run.confidence_score = result.get("confidence")
        agent_run.requires_human_review = result.get("requires_human_review", False)
        agent_run.completed_at = datetime.now()
        agent_run.total_input_tokens = result.get("total_input_tokens", 0)
        agent_run.total_output_tokens = result.get("total_output_tokens", 0)
        agent_run.total_tokens = result.get("total_tokens", 0)
        agent_run.estimated_cost_usd = result.get("estimated_cost_usd", 0.0)
        agent_run.latency_ms = result.get("total_latency_ms", 0)

        await db.commit()
        return InvestigateResponse(**result)

    except Exception as e:
        await db.rollback()
        try:
            from backend.database.connection import AsyncSessionLocal
            async with AsyncSessionLocal() as error_db:
                from sqlalchemy import select
                r = await error_db.execute(select(AgentRun).where(AgentRun.run_id == run_id))
                run_record = r.scalar_one_or_none()
                if run_record:
                    run_record.status = "FAILED"
                    run_record.error_message = str(e)[:500]
                    run_record.completed_at = datetime.utcnow()
                    await error_db.commit()
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=f"Investigation failed: {str(e)}")


@investigate_router.get("/runs", response_model=list[AgentRunSummary])
async def list_runs(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """List all investigation runs with summary info."""
    result = await db.execute(
        select(AgentRun)
        .order_by(AgentRun.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    runs = result.scalars().all()
    return [
        AgentRunSummary(
            run_id=r.run_id,
            user_query=r.user_query,
            task_classification=r.task_classification,
            status=r.status,
            is_valid=r.is_valid,
            confidence_score=r.confidence_score,
            requires_human_review=r.requires_human_review,
            total_tokens=r.total_tokens or 0,
            estimated_cost_usd=r.estimated_cost_usd or 0.0,
            latency_ms=r.latency_ms,
            created_at=r.created_at,
            completed_at=r.completed_at,
        )
        for r in runs
    ]


@investigate_router.get("/runs/{run_id}", response_model=AgentRunDetail)
async def get_run_detail(run_id: str, db: AsyncSession = Depends(get_db)):
    """Get full details of an investigation run including all monitoring events."""
    run = await get_run_or_404(run_id, db)

    events_result = await db.execute(
        select(MonitoringEvent)
        .where(MonitoringEvent.run_id == run_id)
        .order_by(MonitoringEvent.created_at)
    )
    events = events_result.scalars().all()

    tools_result = await db.execute(
        select(ToolCallLog).where(ToolCallLog.run_id == run_id)
    )
    tools = tools_result.scalars().all()

    return AgentRunDetail(
        run=AgentRunSummary(
            run_id=run.run_id,
            user_query=run.user_query,
            task_classification=run.task_classification,
            status=run.status,
            is_valid=run.is_valid,
            confidence_score=run.confidence_score,
            requires_human_review=run.requires_human_review,
            total_tokens=run.total_tokens or 0,
            estimated_cost_usd=run.estimated_cost_usd or 0.0,
            latency_ms=run.latency_ms,
            created_at=run.created_at,
            completed_at=run.completed_at,
        ),
        events=[
            MonitoringEventResponse(
                event_id=e.event_id,
                event_type=e.event_type,
                agent_name=e.agent_name,
                input_summary=e.input_summary or "",
                output_summary=e.output_summary or "",
                input_tokens=e.input_tokens or 0,
                output_tokens=e.output_tokens or 0,
                latency_ms=e.latency_ms or 0,
                model_used=e.model_used or "",
                created_at=e.created_at,
                error=e.error,
            )
            for e in events
        ],
        tool_calls=[
            {
                "tool_name": t.tool_name,
                "tool_input": t.tool_input,
                "tool_output": t.tool_output,
                "success": t.success,
                "latency_ms": t.latency_ms,
                "created_at": str(t.created_at),
            }
            for t in tools
        ],
    )


# ── Knowledge Base ────────────────────────────────────────────────────────────

knowledge_router = APIRouter(prefix="/api/knowledge", tags=["Knowledge Base"])


@knowledge_router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    request: DocumentUploadRequest,
    db: AsyncSession = Depends(get_db),
):
    """Upload and process a knowledge document into the RAG pipeline."""
    pipeline = get_rag_pipeline()
    doc = await pipeline.ingest_document(
        db=db,
        title=request.title,
        filename=f"{request.title.lower().replace(' ', '_')}.txt",
        content=request.content,
        doc_type=request.doc_type,
        category=request.category,
        uploaded_by=request.uploaded_by,
    )

    chunk_count_result = await db.execute(
        select(func.count(DocumentChunk.id)).where(DocumentChunk.document_id == doc.id)
    )
    chunk_count = chunk_count_result.scalar() or 0

    return DocumentResponse(
        doc_id=doc.doc_id,
        title=doc.title,
        doc_type=doc.doc_type,
        category=doc.category,
        is_processed=doc.is_processed,
        chunk_count=chunk_count,
        created_at=doc.created_at,
    )


@knowledge_router.post("/search", response_model=RAGSearchResponse)
async def search_knowledge(
    request: RAGSearchRequest,
    db: AsyncSession = Depends(get_db),
):
    """Semantic search across the knowledge base using pgvector similarity."""
    guardrail = GuardrailEngine()
    check = guardrail.check_input(request.query)
    if not check["safe"]:
        raise HTTPException(status_code=400, detail=check["reason"])

    pipeline = get_rag_pipeline()
    chunks = await pipeline.retrieve(
        db=db,
        query=request.query,
        top_k=request.top_k,
        category_filter=request.category_filter,
    )

    context_preview = pipeline.build_context(chunks[:3], max_tokens=500)

    return RAGSearchResponse(
        query=request.query,
        results=[
            RAGSearchResult(
                chunk_id=c["chunk_id"],
                content=c["content"],
                similarity=c["similarity"],
                doc_title=c["doc_title"],
                doc_type=c["doc_type"],
                category=c["category"],
                filename=c["filename"],
            )
            for c in chunks
        ],
        total_found=len(chunks),
        context_preview=context_preview,
    )


@knowledge_router.get("/documents")
async def list_documents(db: AsyncSession = Depends(get_db)):
    """List all knowledge base documents."""
    result = await db.execute(
        select(Document).order_by(Document.created_at.desc())
    )
    docs = result.scalars().all()
    return [
        {
            "doc_id": d.doc_id,
            "title": d.title,
            "doc_type": d.doc_type,
            "category": d.category,
            "is_processed": d.is_processed,
            "created_at": str(d.created_at),
        }
        for d in docs
    ]


@knowledge_router.get("/documents/{doc_id}")
async def get_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    """Get a single knowledge document with its chunk breakdown."""
    result = await db.execute(
        select(Document).where(Document.doc_id == doc_id)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")

    chunk_res = await db.execute(
        select(DocumentChunk)
        .where(DocumentChunk.document_id == doc.id)
        .order_by(DocumentChunk.chunk_index)
    )
    chunks = chunk_res.scalars().all()

    return {
        "doc_id": doc.doc_id,
        "title": doc.title,
        "filename": doc.filename,
        "doc_type": doc.doc_type,
        "category": doc.category,
        "content": doc.content,
        "is_processed": doc.is_processed,
        "created_at": str(doc.created_at),
        "chunk_count": len(chunks),
        "chunks": [
            {
                "chunk_id": c.chunk_id,
                "chunk_index": c.chunk_index,
                "content": c.content,
                "token_count": c.token_count,
            }
            for c in chunks
        ],
    }



# ── SQL Analysis ──────────────────────────────────────────────────────────────

sql_router = APIRouter(prefix="/api/sql", tags=["SQL Analysis"])


@sql_router.post("/analyze", response_model=SQLAnalysisResponse)
async def analyze_sql(
    request: SQLAnalysisRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Standalone SQL analysis endpoint.
    Natural language → SQL → validated → executed → explained.
    """
    import json
    from langchain_core.messages import HumanMessage, SystemMessage
    from backend.agents.workflow import _get_llm, _parse_json_response
    from backend.agents.prompts import SQL_AGENT_SYSTEM_PROMPT, SQL_AGENT_USER_TEMPLATE, SQL_RESULT_TEMPLATE

    guardrail = GuardrailEngine()
    check = guardrail.check_input(request.question)
    if not check["safe"]:
        raise HTTPException(status_code=400, detail=check["reason"])

    llm = _get_llm(temperature=0.0)
    messages = [
        SystemMessage(content=SQL_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=SQL_AGENT_USER_TEMPLATE.format(question=request.question)),
    ]
    response = await llm.ainvoke(messages)
    parsed = _parse_json_response(response.content, "SQL_AGENT")
    sql_query = parsed.get("sql_query", "")

    sql_check = guardrail.check_sql(sql_query)
    if not sql_check["safe"]:
        return SQLAnalysisResponse(
            sql_query=sql_query,
            query_explanation=parsed.get("query_explanation", ""),
            result_summary=f"Blocked: {sql_check['reason']}",
            data_rows=[],
            key_metrics={},
            row_count=0,
            is_safe=False,
        )

    try:
        async with db.begin_nested():
            result = await db.execute(text(sql_query))
            rows = result.fetchmany(200)
            columns = list(result.keys())
            data_rows = [dict(zip(columns, row)) for row in rows]
    except Exception as exc:
        return SQLAnalysisResponse(
            sql_query=sql_query,
            query_explanation=parsed.get("query_explanation", ""),
            result_summary=f"Query error: {str(exc)[:200]}",
            data_rows=[],
            key_metrics={},
            row_count=0,
            is_safe=True,
        )

    messages2 = [
        SystemMessage(content=SQL_AGENT_SYSTEM_PROMPT),
        HumanMessage(content=SQL_RESULT_TEMPLATE.format(
            results=json.dumps(data_rows[:10], default=str)
        )),
    ]
    response2 = await llm.ainvoke(messages2)
    summary = _parse_json_response(response2.content, "SQL_AGENT_SUMMARY")

    return SQLAnalysisResponse(
        sql_query=sql_query,
        query_explanation=parsed.get("query_explanation", ""),
        result_summary=summary.get("result_summary", ""),
        data_rows=data_rows,
        key_metrics=summary.get("key_metrics", {}),
        row_count=len(data_rows),
        is_safe=True,
    )


# ── Monitoring ────────────────────────────────────────────────────────────────

monitoring_router = APIRouter(prefix="/api/monitoring", tags=["Monitoring"])


@monitoring_router.get("/events")
async def get_monitoring_events(
    run_id: Optional[str] = None,
    agent_name: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """Get monitoring events, optionally filtered by run_id or agent_name."""
    query = select(MonitoringEvent).order_by(MonitoringEvent.created_at.desc()).limit(limit)
    if run_id:
        query = query.where(MonitoringEvent.run_id == run_id)
    if agent_name:
        query = query.where(MonitoringEvent.agent_name == agent_name)

    result = await db.execute(query)
    events = result.scalars().all()
    return [
        {
            "event_id": e.event_id,
            "run_id": e.run_id,
            "event_type": e.event_type,
            "agent_name": e.agent_name,
            "input_summary": e.input_summary,
            "output_summary": e.output_summary,
            "input_tokens": e.input_tokens,
            "output_tokens": e.output_tokens,
            "latency_ms": e.latency_ms,
            "model_used": e.model_used,
            "error": e.error,
            "created_at": str(e.created_at),
        }
        for e in events
    ]


@monitoring_router.get("/stats")
async def get_monitoring_stats(db: AsyncSession = Depends(get_db)):
    """Overall platform statistics for the monitoring dashboard."""
    total_runs = await db.execute(select(func.count(AgentRun.id)))
    completed = await db.execute(select(func.count(AgentRun.id)).where(AgentRun.status == "COMPLETED"))
    failed = await db.execute(select(func.count(AgentRun.id)).where(AgentRun.status == "FAILED"))
    review = await db.execute(select(func.count(AgentRun.id)).where(AgentRun.status == "REVIEW"))
    total_tokens = await db.execute(select(func.sum(AgentRun.total_tokens)))
    total_cost = await db.execute(select(func.sum(AgentRun.estimated_cost_usd)))

    return {
        "total_runs": total_runs.scalar() or 0,
        "completed_runs": completed.scalar() or 0,
        "failed_runs": failed.scalar() or 0,
        "review_runs": review.scalar() or 0,
        "total_tokens_used": total_tokens.scalar() or 0,
        "total_cost_usd": round(float(total_cost.scalar() or 0), 4),
    }


# ── Cost ──────────────────────────────────────────────────────────────────────

cost_router = APIRouter(prefix="/api/cost", tags=["Cost & Usage"])


@cost_router.get("/summary", response_model=CostSummary)
async def get_cost_summary(
    days: int = Query(7, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
):
    """Get cost and token usage summary for a time period."""
    since = datetime.now() - timedelta(days=days)
    result = await db.execute(
        select(
            func.count(AgentRun.id),
            func.sum(AgentRun.total_tokens),
            func.sum(AgentRun.total_input_tokens),
            func.sum(AgentRun.total_output_tokens),
            func.sum(AgentRun.estimated_cost_usd),
            func.avg(AgentRun.latency_ms),
        ).where(AgentRun.created_at >= since)
    )
    row = result.fetchone()

    most_expensive = await db.execute(
        select(AgentRun.run_id)
        .where(AgentRun.created_at >= since)
        .order_by(AgentRun.estimated_cost_usd.desc())
        .limit(1)
    )
    expensive_run = most_expensive.scalar_one_or_none()

    total_runs = (row[0] if row else 0) or 0
    total_cost = float((row[4] if row else 0) or 0)

    return CostSummary(
        period=f"Last {days} days",
        total_runs=total_runs,
        total_tokens=(row[1] if row else 0) or 0,
        total_input_tokens=(row[2] if row else 0) or 0,
        total_output_tokens=(row[3] if row else 0) or 0,
        total_cost_usd=round(total_cost, 4),
        avg_cost_per_run=round(total_cost / total_runs, 6) if total_runs > 0 else 0.0,
        avg_latency_ms=round(float((row[5] if row else 0) or 0)),
        most_expensive_run_id=expensive_run,
    )


# ── Evaluation ────────────────────────────────────────────────────────────────

evaluation_router = APIRouter(prefix="/api/evaluation", tags=["Evaluation"])


@evaluation_router.post("/run", response_model=EvalSuiteResponse)
async def run_evaluation(
    request: EvalRunRequest,
    db: AsyncSession = Depends(get_db),
):
    """Run the AI evaluation suite and return quality metrics."""
    evaluator = AIEvaluator()
    dataset_path = request.dataset_path or settings.evaluation_dataset_path
    result = await evaluator.run_evaluation_suite(db=db, dataset_path=dataset_path)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return EvalSuiteResponse(**result)


@evaluation_router.get("/results")
async def get_evaluation_results(
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Get recent evaluation results."""
    result = await db.execute(
        select(EvaluationResult)
        .order_by(EvaluationResult.created_at.desc())
        .limit(limit)
    )
    evals = result.scalars().all()
    return [
        {
            "eval_id": e.eval_id,
            "question": e.question,
            "overall_score": e.overall_score,
            "answer_relevance": e.answer_relevance,
            "faithfulness": e.faithfulness,
            "retrieval_precision": e.retrieval_precision,
            "retrieval_recall": e.retrieval_recall,
            "context_utilization": e.context_utilization,
            "structured_output_valid": e.structured_output_valid,
            "input_tokens": e.input_tokens,
            "output_tokens": e.output_tokens,
            "latency_ms": e.latency_ms,
            "created_at": str(e.created_at),
        }
        for e in evals
    ]
