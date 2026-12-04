"""
api/schemas.py — Pydantic request/response models for all API endpoints.

Using strict Pydantic models ensures:
  - All incoming requests are validated before reaching business logic
  - All responses are typed, making the API contract explicit
  - OpenAPI/Swagger docs are automatically generated
"""

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator


# ── Investigation ─────────────────────────────────────────────────────────────

class InvestigateRequest(BaseModel):
    user_query: str = Field(..., min_length=5, max_length=4000,
                            description="The incident or operational question to investigate")
    include_sql: bool = Field(True, description="Whether to include SQL data analysis")
    include_rag: bool = Field(True, description="Whether to search the knowledge base")
    include_tools: bool = Field(True, description="Whether to call operational tools")

    @field_validator("user_query")
    @classmethod
    def sanitize_query(cls, v: str) -> str:
        return v.strip()


class EvidenceItem(BaseModel):
    source: str
    finding: str
    type: str   # FACT or HYPOTHESIS


class PossibleCause(BaseModel):
    cause: str
    evidence_support: list[str]
    confidence: float
    type: str


class InvestigationReport(BaseModel):
    incident_title: str
    summary: str
    timeline: list[dict]
    evidence: list[EvidenceItem]
    possible_causes: list[PossibleCause]
    impact_assessment: str
    recommended_next_steps: list[str]
    confidence: float
    requires_human_review: bool


class ValidationResult(BaseModel):
    is_valid: bool
    confidence: float
    issues: list[dict]
    evidence_verified: list[str]
    unsupported_claims: list[str]
    contradictions: list[str]
    recommendation: str
    reviewer_notes: str


class AgentTraceStep(BaseModel):
    agent: str
    status: str
    latency_ms: int
    output: Optional[dict] = None


class InvestigateResponse(BaseModel):
    run_id: str
    user_query: str
    task_classification: str
    execution_plan: str
    sql_result: Optional[dict] = None
    rag_result: Optional[dict] = None
    tool_result: Optional[dict] = None
    investigation_result: Optional[dict] = None
    validation_result: Optional[dict] = None
    is_valid: bool
    confidence: float
    requires_human_review: bool
    agent_trace: list[dict]
    errors: list[str]
    total_latency_ms: int
    total_input_tokens: int
    total_output_tokens: int
    total_tokens: int
    estimated_cost_usd: float


# ── RAG / Knowledge Base ──────────────────────────────────────────────────────

class DocumentUploadRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=300)
    content: str = Field(..., min_length=10)
    doc_type: str = Field("POLICY", pattern="^(POLICY|PROCEDURE|FAQ|SOP|RUNBOOK|GUIDE)$")
    category: str = Field("GENERAL", max_length=100)
    uploaded_by: str = Field("api-user", max_length=100)


class DocumentResponse(BaseModel):
    doc_id: str
    title: str
    doc_type: str
    category: str
    is_processed: bool
    chunk_count: int
    created_at: datetime


class RAGSearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=1000)
    top_k: int = Field(5, ge=1, le=20)
    category_filter: Optional[str] = None


class RAGSearchResult(BaseModel):
    chunk_id: str
    content: str
    similarity: float
    doc_title: str
    doc_type: str
    category: str
    filename: str


class RAGSearchResponse(BaseModel):
    query: str
    results: list[RAGSearchResult]
    total_found: int
    context_preview: str


# ── SQL Analysis ──────────────────────────────────────────────────────────────

class SQLAnalysisRequest(BaseModel):
    question: str = Field(..., min_length=5, max_length=1000)


class SQLAnalysisResponse(BaseModel):
    sql_query: str
    query_explanation: str
    result_summary: str
    data_rows: list[dict]
    key_metrics: dict
    row_count: int
    is_safe: bool


# ── Monitoring ────────────────────────────────────────────────────────────────

class AgentRunSummary(BaseModel):
    run_id: str
    user_query: str
    task_classification: Optional[str]
    status: str
    is_valid: Optional[bool]
    confidence_score: Optional[float]
    requires_human_review: bool
    total_tokens: int
    estimated_cost_usd: float
    latency_ms: Optional[int]
    created_at: datetime
    completed_at: Optional[datetime]


class MonitoringEventResponse(BaseModel):
    model_config = {"protected_namespaces": ()}

    event_id: str
    event_type: str
    agent_name: str
    input_summary: str
    output_summary: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    model_used: str
    created_at: datetime
    error: Optional[str]


class AgentRunDetail(BaseModel):
    run: AgentRunSummary
    events: list[MonitoringEventResponse]
    tool_calls: list[dict]


class CostSummary(BaseModel):
    period: str
    total_runs: int
    total_tokens: int
    total_input_tokens: int
    total_output_tokens: int
    total_cost_usd: float
    avg_cost_per_run: float
    avg_latency_ms: float
    most_expensive_run_id: Optional[str]


# ── Evaluation ────────────────────────────────────────────────────────────────

class EvalRunRequest(BaseModel):
    dataset_path: Optional[str] = None  # if None, uses default


class EvalResultSummary(BaseModel):
    eval_id: str
    question: str
    overall_score: float
    answer_relevance: Optional[float]
    faithfulness: Optional[float]
    retrieval_precision: Optional[float]
    created_at: datetime


class EvalSuiteResponse(BaseModel):
    summary: dict
    individual_results: list[dict]


# ── General ───────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    vector_store: str
    provider: str = "OpenAI Enterprise Cloud"
    model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    mode: str = "Enterprise Cloud"
    online_ready: bool = True


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    run_id: Optional[str] = None
