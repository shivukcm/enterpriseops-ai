"""
database/models.py — All SQLAlchemy ORM models.

Tables: customers, orders, payments, services, incidents, employees,
        documents, document_chunks, agent_runs, tool_calls,
        evaluation_results, monitoring_events
"""

import uuid
from datetime import datetime
from typing import Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from backend.database.connection import Base
from backend.config import settings


# ── Helpers ───────────────────────────────────────────────────────────────────

def _uuid():
    return str(uuid.uuid4())


def _now():
    return datetime.utcnow()


# ── Business domain tables ────────────────────────────────────────────────────

class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    customer_code = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    phone = Column(String(30))
    segment = Column(String(50))           # ENTERPRISE, SMB, RETAIL
    region = Column(String(50))
    created_at = Column(DateTime, default=_now)
    is_active = Column(Boolean, default=True)

    orders = relationship("Order", back_populates="customer")
    payments = relationship("Payment", back_populates="customer")


class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    service_code = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    category = Column(String(50))          # PAYMENT, AUTH, NOTIFICATION, etc.
    owner_team = Column(String(100))
    sla_uptime_pct = Column(Float, default=99.9)
    current_status = Column(String(20), default="OPERATIONAL")  # OPERATIONAL, DEGRADED, DOWN
    dependencies = Column(JSON)             # list of dependent service codes
    created_at = Column(DateTime, default=_now)
    updated_at = Column(DateTime, default=_now, onupdate=_now)

    incidents = relationship("Incident", back_populates="service")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, nullable=False)
    department = Column(String(100))
    role = Column(String(100))
    team = Column(String(100))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=_now)


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String(64), unique=True, nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=True)
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    status = Column(String(20), nullable=False)   # PENDING, COMPLETED, FAILED, REFUNDED
    created_at = Column(DateTime, default=_now)
    completed_at = Column(DateTime, nullable=True)

    customer = relationship("Customer", back_populates="orders")
    payments = relationship("Payment", back_populates="order")


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    payment_ref = Column(String(100), unique=True, nullable=False, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    method = Column(String(30))                   # CARD, UPI, NETBANKING, WALLET
    gateway = Column(String(50))                  # STRIPE, RAZORPAY, PAYPAL
    status = Column(String(20), nullable=False)   # SUCCESS, FAILED, PENDING, REFUNDED
    failure_reason = Column(String(200), nullable=True)
    failure_code = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=_now)
    processed_at = Column(DateTime, nullable=True)

    order = relationship("Order", back_populates="payments")
    customer = relationship("Customer", back_populates="payments")


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(String(30), unique=True, nullable=False, index=True)
    title = Column(String(300), nullable=False)
    description = Column(Text)
    severity = Column(String(20), nullable=False)   # P1 P2 P3 P4
    status = Column(String(20), default="OPEN")     # OPEN, INVESTIGATING, RESOLVED, CLOSED
    service_id = Column(Integer, ForeignKey("services.id"), nullable=True)
    assigned_team = Column(String(100))
    root_cause = Column(Text, nullable=True)
    resolution = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_now)
    resolved_at = Column(DateTime, nullable=True)

    service = relationship("Service", back_populates="incidents")


# ── Knowledge / RAG tables ────────────────────────────────────────────────────

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    doc_id = Column(String(40), unique=True, nullable=False, default=_uuid, index=True)
    title = Column(String(300), nullable=False)
    filename = Column(String(300), nullable=False)
    doc_type = Column(String(50))             # POLICY, PROCEDURE, FAQ, SOP, RUNBOOK
    category = Column(String(100))
    content = Column(Text, nullable=False)    # raw text content
    doc_metadata = Column("metadata", JSON, default=dict)
    uploaded_by = Column(String(100))
    created_at = Column(DateTime, default=_now)
    is_processed = Column(Boolean, default=False)

    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    chunk_id = Column(String(40), unique=True, nullable=False, default=_uuid, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    token_count = Column(Integer)
    embedding = Column(Vector(settings.embedding_dimensions))
    chunk_metadata = Column("metadata", JSON, default=dict)
    created_at = Column(DateTime, default=_now)

    document = relationship("Document", back_populates="chunks")


# ── Agent execution tracking ──────────────────────────────────────────────────

class AgentRun(Base):
    __tablename__ = "agent_runs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(40), unique=True, nullable=False, default=_uuid, index=True)
    user_query = Column(Text, nullable=False)
    task_classification = Column(String(100))
    status = Column(String(20), default="RUNNING")   # RUNNING, COMPLETED, FAILED, REVIEW
    agents_executed = Column(JSON, default=list)      # ordered list of agent names
    final_report = Column(JSON, nullable=True)
    is_valid = Column(Boolean, nullable=True)
    confidence_score = Column(Float, nullable=True)
    requires_human_review = Column(Boolean, default=False)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_now)
    completed_at = Column(DateTime, nullable=True)

    # Cost/token tracking
    total_input_tokens = Column(Integer, default=0)
    total_output_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    estimated_cost_usd = Column(Float, default=0.0)
    latency_ms = Column(Integer, nullable=True)

    monitoring_events = relationship("MonitoringEvent", back_populates="agent_run")
    tool_calls = relationship("ToolCallLog", back_populates="agent_run")


class MonitoringEvent(Base):
    __tablename__ = "monitoring_events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(40), unique=True, nullable=False, default=_uuid)
    agent_run_id = Column(Integer, ForeignKey("agent_runs.id"), nullable=True)
    run_id = Column(String(40), nullable=False, index=True)

    event_type = Column(String(50))     # LLM_CALL, RETRIEVAL, TOOL_CALL, AGENT_START, AGENT_END, ERROR
    agent_name = Column(String(100))
    input_summary = Column(Text)
    output_summary = Column(Text)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    latency_ms = Column(Integer, default=0)
    model_used = Column(String(100))
    event_metadata = Column("metadata", JSON, default=dict)
    error = Column(Text, nullable=True)
    created_at = Column(DateTime, default=_now)

    agent_run = relationship("AgentRun", back_populates="monitoring_events")


class ToolCallLog(Base):
    __tablename__ = "tool_calls"

    id = Column(Integer, primary_key=True, index=True)
    tool_call_id = Column(String(40), unique=True, nullable=False, default=_uuid)
    agent_run_id = Column(Integer, ForeignKey("agent_runs.id"), nullable=False)
    run_id = Column(String(40), nullable=False, index=True)

    tool_name = Column(String(100), nullable=False)
    tool_input = Column(JSON)
    tool_output = Column(JSON, nullable=True)
    is_authorized = Column(Boolean, default=True)
    success = Column(Boolean, default=True)
    error = Column(Text, nullable=True)
    latency_ms = Column(Integer, default=0)
    created_at = Column(DateTime, default=_now)

    agent_run = relationship("AgentRun", back_populates="tool_calls")


# ── Evaluation ────────────────────────────────────────────────────────────────

class EvaluationResult(Base):
    __tablename__ = "evaluation_results"

    id = Column(Integer, primary_key=True, index=True)
    eval_id = Column(String(40), unique=True, nullable=False, default=_uuid, index=True)
    question = Column(Text, nullable=False)
    expected_answer = Column(Text)
    generated_answer = Column(Text)
    retrieved_context = Column(JSON)

    # Metrics (0.0–1.0)
    retrieval_precision = Column(Float, nullable=True)
    retrieval_recall = Column(Float, nullable=True)
    answer_relevance = Column(Float, nullable=True)
    faithfulness = Column(Float, nullable=True)
    context_utilization = Column(Float, nullable=True)
    structured_output_valid = Column(Boolean, nullable=True)
    overall_score = Column(Float, nullable=True)

    agent_run_id = Column(Integer, ForeignKey("agent_runs.id"), nullable=True)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    latency_ms = Column(Integer, default=0)
    created_at = Column(DateTime, default=_now)
