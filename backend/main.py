"""
main.py — FastAPI application entry point.

Responsibilities:
  - Configure the FastAPI app
  - Register all routers
  - Application lifespan: init DB + seed data + load knowledge documents
  - CORS middleware
  - Global exception handler
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.routes import (
    cost_router,
    evaluation_router,
    health_router,
    investigate_router,
    knowledge_router,
    monitoring_router,
    sql_router,
)
from backend.config import settings
from backend.database.connection import init_db
from backend.database.seed import seed_database
from backend.rag.pipeline import get_rag_pipeline

logging.basicConfig(
    level=getattr(logging, settings.log_level, logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


# ── Knowledge base seeding ────────────────────────────────────────────────────

ENTERPRISE_DOCS = [
    {
        "title": "Stripe Payment Error Codes (External — Stripe Public Documentation)",
        "doc_type": "GUIDE",
        "category": "PAYMENT",
        "source": "stripe.com",
        "is_internal": False,
        "content": """
# Stripe Payment Error Codes — External Reference (Stripe Public Documentation)

This document contains Stripe's public API error code reference. It is third-party
documentation published by Stripe, not internal EnterpriseOps AI policy. Use it for
reference when interpreting payment gateway errors returned by Stripe.

Source: https://docs.stripe.com/api/errors

The following table describes Stripe error codes. When an API error has a `code`
value, its `doc_url` attribute contains a link to that error code's entry.

Card decline errors:
- `card_declined` — The card has been declined. The error also includes a `decline_code`.
- `insufficient_funds` — The customer's account has insufficient funds.
- `expired_card` — The card has expired.
- `incorrect_number` — The card number is invalid.
- `incorrect_cvc` — The card's security code is incorrect.
- `incorrect_expiry_month` / `incorrect_expiry_year` — The card's expiry date is incorrect.
- `processing_error` — An error occurred while processing the card.

API errors:
- `api_key_expired` — The API key provided has expired.
- `authentication_required` — The payment requires authentication to proceed.
- `rate_limit` — Too many requests hit the API too quickly.
- `resource_missing` — The ID provided isn't valid.
- `account_invalid` — The API key can't access the specified Account (HTTP 403).
- `livemode_mismatch` — Test and live mode keys are not mixed.
- `idempotency_key_in_use` — Duplicate request detected.
- `lock_timeout` — Object is being accessed by another request; retry.

PaymentIntent errors:
- `payment_intent_payment_attempt_failed` — The latest payment attempt failed.
- `payment_intent_authentication_failure` — The payment method failed authentication.
- `payment_method_provider_decline` — Declined by the issuer or customer.
- `payment_method_provider_timeout` — The payment method failed due to a timeout.
""",
    },
    {
        "title": "Payment Service Architecture and Dependencies",
        "doc_type": "SOP",
        "category": "PAYMENT",
        "content": """
Payment Processing Service (SVC-PAY) — Architecture Overview

The Payment Processing Service handles all financial transactions across the enterprise platform. 
It integrates with three external payment gateways: Stripe (primary), Razorpay (secondary), and PayPal (tertiary).

CRITICAL DEPENDENCIES:
1. Authentication Service (SVC-AUTH): Every payment request requires a valid session token verified by SVC-AUTH.
   - If SVC-AUTH is degraded, payment requests may fail with UNAUTHORIZED errors.
   - Circuit breaker timeout: 5 seconds.
   
2. Fraud Detection Service (SVC-FRAUD): All transactions above $100 USD are screened by SVC-FRAUD.
   - SVC-FRAUD uses ML models to score transaction risk (0.0–1.0).
   - Transactions with risk score > 0.85 are automatically blocked (failure code E1002).
   - If SVC-FRAUD response time exceeds 2000ms, requests are queued and retried.
   - KNOWN ISSUE: High latency in SVC-FRAUD causes cascading timeouts in SVC-PAY.

FAILURE MODES:
- E1001: Insufficient funds (customer account)
- E1002: FRAUD_DETECTION_BLOCK — transaction flagged by SVC-FRAUD
- E1003: GATEWAY_TIMEOUT — external gateway did not respond within 10 seconds
- E1004: NETWORK_ERROR — internal network partition
- E1005: CARD_DECLINED — issuing bank declined

RUNBOOK — Payment Failure Spike:
1. Check SVC-FRAUD latency metrics (threshold: >500ms average = degraded)
2. Check SVC-AUTH error rate (threshold: >1% errors = degraded)
3. If SVC-FRAUD latency > 2000ms, escalate to Risk Engineering team immediately
4. If failure_code is predominantly E1002, root cause is likely SVC-FRAUD misbehavior
5. Consider enabling FRAUD_BYPASS_MODE (requires P1 approval from Risk team lead)
""",
    },
    {
        "title": "Incident Management Procedure",
        "doc_type": "PROCEDURE",
        "category": "OPERATIONS",
        "content": """
Enterprise Incident Management Standard Operating Procedure v3.2

SEVERITY CLASSIFICATION:
- P1 (Critical): Customer-facing service fully unavailable. Revenue impact > $10,000/hour.
  Response time: 15 minutes. Escalation: VP Engineering + CTO.
- P2 (High): Significant degradation affecting > 20% of users. Revenue impact > $1,000/hour.
  Response time: 30 minutes. Escalation: Engineering Director.
- P3 (Medium): Partial degradation affecting < 20% of users.
  Response time: 2 hours.
- P4 (Low): Minor issue, workaround available.
  Response time: 24 hours.

INCIDENT RESPONSE STEPS:
1. Detection: Alert triggered by monitoring system (Prometheus/PagerDuty).
2. Triage: On-call engineer assesses severity and creates incident ticket.
3. Communication: Status page updated within 10 minutes of P1/P2 detection.
4. Investigation: Runbook followed, logs and metrics collected.
5. Mitigation: Immediate workaround applied to restore service.
6. Root Cause Analysis: Post-incident RCA completed within 48 hours for P1/P2.
7. Action Items: Preventative measures documented and tracked.

ESCALATION CONTACTS:
- Payments: payments-oncall@enterprise.com
- Identity/Auth: identity-oncall@enterprise.com
- Platform: platform-oncall@enterprise.com
- Risk/Fraud: risk-oncall@enterprise.com
""",
    },
    {
        "title": "Fraud Detection Service — Technical Documentation",
        "doc_type": "RUNBOOK",
        "category": "RISK",
        "content": """
Fraud Detection Service (SVC-FRAUD) — Technical Documentation

SERVICE OVERVIEW:
SVC-FRAUD provides real-time ML-based transaction risk scoring. It processes 50,000+ 
transactions per hour at peak load. The service uses an ensemble of three ML models:
- Gradient Boosting Classifier (primary)
- LSTM sequence model (for pattern detection)  
- Rule-based engine (for known fraud patterns)

PERFORMANCE SLAs:
- P95 response time: < 200ms
- P99 response time: < 500ms
- Availability: 99.9% uptime

KNOWN PERFORMANCE ISSUES:
1. Model retraining pipeline: Every Sunday 02:00–04:00 UTC, model retraining may cause
   elevated response times (P99 up to 2000ms). Payment service should use cached scores
   during this window.
2. High cardinality features: Transactions from new merchant IDs cause additional 
   feature computation overhead (+50ms per request).

DEGRADATION INDICATORS:
- CPU utilization > 85% sustained for 5+ minutes
- Memory usage > 80% of 16GB limit
- Response time P95 > 500ms sustained for 2+ minutes
- Error rate > 0.5%

IMPACT ON PAYMENT SERVICE:
When SVC-FRAUD is degraded:
- Transactions above $100 accumulate in the payment queue
- After 30 seconds queue depth, payments begin failing with E1002 errors
- This manifests as a payment failure spike that appears unrelated to SVC-FRAUD
  but is directly caused by it

REMEDIATION:
1. If memory > 90%: Restart fraud-service-pod-* (pods are stateless)
2. If CPU > 90%: Scale horizontally (fraud-service can handle up to 10 replicas)
3. Emergency: Enable FRAUD_BYPASS_MODE via feature flag for low-risk transactions
""",
    },
    {
        "title": "Enterprise IT Security Policy — Data Access",
        "doc_type": "POLICY",
        "category": "SECURITY",
        "content": """
Enterprise IT Security Policy v5.1 — Data Access and Query Controls

SECTION 4: DATABASE ACCESS CONTROLS

4.1 Permitted Operations:
- Operations analysts and engineers may only execute READ (SELECT) queries 
  against production databases.
- Write operations (INSERT, UPDATE, DELETE) are restricted to application 
  service accounts only.
- DDL operations (CREATE, DROP, ALTER) require a change request ticket and 
  DBA approval.

4.2 Query Guidelines:
- All queries must include appropriate date filters to prevent full-table scans.
- Queries returning > 10,000 rows must be reviewed by the Data team.
- Production database queries must not exceed 30 seconds execution time.

4.3 Sensitive Data:
- Payment card data (PAN, CVV) is tokenized. Raw card data is never stored.
- Customer PII (email, phone) must not be exported without CISO approval.
- Incident reports may reference aggregate statistics but not individual PII.

SECTION 5: AI AND AUTOMATION CONTROLS

5.1 AI-Generated Queries:
- All SQL generated by AI systems must be validated against the allowlist.
- AI systems may not execute DML or DDL statements.
- AI-generated incident reports must be reviewed by a human analyst for P1/P2 incidents.

5.2 Tool Authorization:
- Automated tools may only call pre-approved API endpoints.
- Tool calls are logged and audited weekly.
- Unauthorized tool executions are escalated to the Security Operations Center.
""",
    },
]


async def seed_knowledge_base():
    """Load enterprise knowledge documents into the RAG pipeline on startup."""
    from backend.database.connection import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        from sqlalchemy import select
        from backend.database.models import Document, DocumentChunk

        # Check if chunks are already populated
        chunks_check = await db.execute(select(DocumentChunk).limit(1))
        if chunks_check.scalar_one_or_none():
            logger.info("✓ Knowledge base already seeded and indexed, skipping.")
            return

        pipeline = get_rag_pipeline()

        # If documents already exist but chunks were purged (e.g. after dimension migration)
        docs_res = await db.execute(select(Document))
        existing_docs = docs_res.scalars().all()
        if existing_docs:
            logger.info("⏳ Re-indexing %d existing documents for %s...", len(existing_docs), settings.provider_name)
            for doc in existing_docs:
                chunks = pipeline.splitter.split_text(doc.content)
                if not chunks:
                    continue
                try:
                    embeddings = await pipeline.embedder.aembed_documents(chunks)
                except Exception as e:
                    logger.warning("Embedding API deferred: %s. Using initial vectors.", e)
                    embeddings = [[0.0] * settings.embedding_dimensions for _ in chunks]
                for idx, (chunk_text, embedding) in enumerate(zip(chunks, embeddings)):
                    chunk_rec = DocumentChunk(
                        document_id=doc.id,
                        chunk_index=idx,
                        content=chunk_text,
                        token_count=len(chunk_text.split()),
                        embedding=embedding,
                    )
                    db.add(chunk_rec)
                doc.is_processed = True
            await db.commit()
            logger.info("✓ Knowledge base re-indexed successfully.")
            return

        logger.info("⏳ Seeding knowledge base with enterprise documents...")
        for doc_data in ENTERPRISE_DOCS:
            try:
                doc_metadata = {}
                if doc_data.get("source"):
                    doc_metadata["source"] = doc_data["source"]
                if "is_internal" in doc_data:
                    doc_metadata["is_internal"] = doc_data["is_internal"]

                await pipeline.ingest_document(
                    db=db,
                    title=doc_data["title"],
                    filename=doc_data["title"].lower().replace(" ", "_") + ".txt",
                    content=doc_data["content"].strip(),
                    doc_type=doc_data["doc_type"],
                    category=doc_data["category"],
                    uploaded_by="system",
                    doc_metadata=doc_metadata,
                )
                logger.info(f"  ✓ Ingested: {doc_data['title']}")
            except Exception as e:
                logger.warning("Direct ingestion deferred for %s: %s", doc_data["title"], e)

        logger.info("✓ Knowledge base ready.")


# ── Application lifespan ──────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database, seed data, and knowledge base on startup."""
    logger.info(
        f"Starting {settings.app_name} v{settings.app_version} "
        f"[Provider: {settings.provider_name} | Mode: {settings.execution_mode}]..."
    )
    
    await init_db()
    logger.info("✓ Database tables initialized.")
    
    await seed_database()
    
    # Seed knowledge base
    try:
        await seed_knowledge_base()
    except Exception as e:
        logger.warning(f"Knowledge base seeding skipped: {e}")

    logger.info(f"✓ {settings.app_name} ready in {settings.execution_mode} mode.")
    yield

    logger.info("Shutting down...")


# ── Application factory ───────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Multi-Agent Enterprise Operations & Incident Resolution Platform. "
            "Supports any AI API provider (OpenAI, Groq, DeepSeek, OpenRouter, Together, Gemini, Ollama) "
            "and runs both online and offline."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS — allow any online origins + regex for cloud/LAN/tunnel deployment
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=r"^https?://.*$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(f"Unhandled exception: {exc}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": "Internal server error", "detail": str(exc)[:200]},
        )

    # Register routers
    app.include_router(health_router)
    app.include_router(investigate_router)
    app.include_router(knowledge_router)
    app.include_router(sql_router)
    app.include_router(monitoring_router)
    app.include_router(cost_router)
    app.include_router(evaluation_router)

    # Full-Stack Static Assets: serve built React frontend if dist directory exists
    import os
    from fastapi.staticfiles import StaticFiles
    dist_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend", "dist")
    if os.path.exists(dist_dir):
        app.mount("/", StaticFiles(directory=dist_dir, html=True), name="frontend")

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=settings.debug)
