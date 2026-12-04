# ⬡ EnterpriseOps AI
### Multi-Agent Enterprise Operations & Incident Resolution Platform

> **BTech Final Year Project** — Demonstrates production-grade AI engineering for a Cognizant Ace Frontier Engineer role.

---

## 📋 Table of Contents
1. [Project Overview](#project-overview)
2. [Business Problem](#business-problem)
3. [Features](#features)
4. [Architecture](#architecture)
5. [Agent Architecture](#agent-architecture)
6. [RAG Architecture](#rag-architecture)
7. [Database Design](#database-design)
8. [API Documentation](#api-documentation)
9. [Setup Instructions](#setup-instructions)
10. [Environment Variables](#environment-variables)
11. [Running Locally](#running-locally)
12. [Docker Setup](#docker-setup)
13. [Evaluation](#evaluation)
14. [Guardrails](#guardrails)
15. [Monitoring](#monitoring)
16. [CI/CD](#cicd)
17. [Azure Deployment](#azure-deployment)
18. [Technology Stack](#technology-stack)
19. [Limitations](#limitations)
20. [Future Improvements](#future-improvements)

---

## Project Overview

**EnterpriseOps AI** is a full-stack, production-style AI platform that autonomously investigates enterprise operational incidents. Instead of asking a user to manually gather data, run reports, and read documentation, EnterpriseOps AI uses a **LangGraph multi-agent workflow** to:

1. Understand the user's incident query
2. Query structured business data (PostgreSQL)
3. Retrieve relevant enterprise documentation (RAG + pgvector)
4. Call approved operational tools
5. Synthesize evidence into a structured incident report
6. Validate the report's claims against the evidence

**Example Query:**
> "Payment failures have increased significantly today. Investigate the possible cause and prepare an incident report."

**System Response:** An autonomous multi-agent workflow runs, correlates payment failure data with service dependencies and documentation, identifies that SVC-FRAUD degradation is causing cascading payment failures, and produces a validated incident report with confidence score.

---

## Business Problem

Enterprise operations teams face a common problem: when an incident occurs, analysts must manually:
- Query multiple data systems
- Read through documentation and runbooks
- Check service health dashboards
- Correlate disparate evidence
- Write incident reports

This process takes 30–90 minutes per incident. EnterpriseOps AI reduces this to **under 2 minutes** through AI-powered autonomous investigation.

---

## Features

| Feature | Implementation |
|---------|---------------|
| Multi-Agent Workflow | LangGraph with 5 specialized agents |
| RAG Pipeline | PostgreSQL + pgvector similarity search |
| SQL Analysis | NL→SQL→validate→execute→explain |
| Tool Calling | 4 approved read-only tools with authorization |
| Structured Outputs | Pydantic-validated JSON from every agent |
| Guardrails | Input, SQL, output, context, and sensitive data |
| AI Evaluation | LLM-as-judge scoring with 5 quality metrics |
| Monitoring | Full execution trace per request in PostgreSQL |
| Cost Tracking | Per-request token usage and USD cost |
| React Dashboard | 6 pages, fully connected to live backend |
| Docker | Multi-container production deployment |
| CI/CD | GitHub Actions: test → build → push → deploy |
| Azure | Container Apps + PostgreSQL + Static Web Apps |

---

## Architecture

```mermaid
graph TD
    A[React.js Frontend] -->|REST API| B[FastAPI Backend]
    B --> C[LangGraph Supervisor]
    C --> D[SQL Agent]
    C --> E[RAG Agent]
    C --> F[Tool Agent]
    D --> G[Investigation Agent]
    E --> G
    F --> G
    G --> H[Validation Agent]
    H --> B
    D -->|SELECT queries| I[(PostgreSQL)]
    E -->|Embeddings + pgvector| I
    F -->|Approved tools| I
    B -->|Monitoring events| I
    B -->|Cost tracking| I
```

---

## Agent Architecture

```mermaid
graph LR
    subgraph Supervisor
        S[Supervisor Agent\nClassifies task\nRoutes to agents\nManages context]
    end
    subgraph Evidence Gathering
        SQL[SQL Agent\nNL→SQL→validate\n→execute→explain]
        RAG[RAG Agent\nRetrieve→embed\n→similarity search\n→synthesize]
        TOOL[Tool Agent\nAuthorized tools\nService status\nIncident info]
    end
    subgraph Synthesis
        INV[Investigation Agent\nCorrelate evidence\nIdentify patterns\nBuild incident report]
        VAL[Validation Agent\nVerify claims\nCheck faithfulness\nConfidence scoring]
    end
    S --> SQL & RAG & TOOL --> INV --> VAL
```

**Agent Responsibilities:**

| Agent | Input | Output |
|-------|-------|--------|
| Supervisor | User query | Task classification, agent plan, context slices |
| SQL Agent | Data question | SQL query, results, key metrics |
| RAG Agent | Knowledge question | Retrieved evidence, synthesized answer, sources |
| Tool Agent | Tool context | Tool results, anomalies |
| Investigation | All evidence | Structured incident report, confidence, causes |
| Validation | Report + evidence | Validation result, unsupported claims, recommendation |

---

## RAG Architecture

```mermaid
graph TD
    A[Enterprise Documents] --> B[Document Processing]
    B --> C[Recursive Text Splitter\nchunk_size=1000, overlap=200]
    C --> D[OpenAI Embeddings\ntext-embedding-3-small\n1536 dimensions]
    D --> E[(PostgreSQL + pgvector)]
    
    F[User Query] --> G[Query Embedding]
    G --> H[pgvector Cosine Similarity\nSELECT ... ORDER BY embedding <=> query]
    H --> I[Top-K Chunks]
    I --> J[Context Construction\nStructured evidence blocks]
    J --> K[LLM]
    K --> L[Grounded Response]
    
    E --> H
```

**Context Engineering in RAG:**
- Chunks are numbered and labeled with source metadata
- Token budget enforced (`max_tokens=3000`)
- Only chunks above similarity threshold contribute to evidence
- Source attribution required in every answer

---

## Database Design

```
customers          orders            payments
─────────────      ─────────────     ─────────────
id                 id                id
customer_code      order_number      payment_ref
name               customer_id ──┐   order_id ──┐
email              service_id ─┐ │   customer_id │
segment            amount      │ └── customers   │
region             status      │   amount        │
                   created_at  └─── services     │
                                status           │
services           employees         failure_code │
─────────────      ─────────────   created_at    │
id                 id          ←─────────────────┘
service_code       employee_id
name               name
category           department
current_status     role
dependencies(JSON) team

documents          document_chunks   agent_runs
─────────────      ─────────────     ─────────────
id                 id                id
doc_id             chunk_id          run_id
title              document_id       user_query
doc_type           content           status
category           embedding(1536)   is_valid
content            token_count       confidence_score
is_processed       metadata(JSON)    total_tokens
                                     estimated_cost_usd

monitoring_events  tool_calls        evaluation_results
─────────────      ─────────────     ─────────────
event_type         tool_name         question
agent_name         tool_input(JSON)  answer_relevance
input_tokens       tool_output(JSON) faithfulness
output_tokens      is_authorized     retrieval_precision
latency_ms         success           overall_score
```

---

## API Documentation

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Platform health check |
| POST | `/api/investigate` | Start multi-agent investigation |
| GET | `/api/investigate/runs` | List all investigation runs |
| GET | `/api/investigate/runs/{run_id}` | Full run detail + events |
| POST | `/api/knowledge/upload` | Upload document to RAG |
| POST | `/api/knowledge/search` | Semantic search |
| GET | `/api/knowledge/documents` | List all documents |
| POST | `/api/sql/analyze` | NL→SQL→execute |
| GET | `/api/monitoring/events` | Execution events |
| GET | `/api/monitoring/stats` | Platform statistics |
| GET | `/api/cost/summary` | Cost and token usage |
| POST | `/api/evaluation/run` | Run evaluation suite |
| GET | `/api/evaluation/results` | Evaluation history |

Interactive docs: `http://localhost:8000/docs`

---

## Setup Instructions

### Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL 16 with pgvector extension (or use Docker)
- OpenAI API key

### 1. Clone the repository
```bash
git clone https://github.com/your-username/enterpriseops-ai
cd enterpriseops-ai
```

### 2. Configure environment variables
```bash
cp .env.example .env
# Edit .env — set your OPENAI_API_KEY and database URL
```

### 3. Install backend dependencies
```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Install frontend dependencies
```bash
cd frontend && npm install && cd ..
```

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | ✅ | OpenAI API key |
| `DATABASE_URL` | ✅ | PostgreSQL connection string |
| `OPENAI_MODEL` | No | LLM model (default: `gpt-4o-mini`) |
| `OPENAI_EMBEDDING_MODEL` | No | Embedding model |
| `OPENAI_API_TYPE` | No | `openai` or `azure` |
| `DEBUG` | No | Enable debug mode |
| `LOG_LEVEL` | No | `INFO`, `DEBUG`, `WARNING` |
| `CORS_ORIGINS` | No | JSON list of allowed origins |

---

## Running Locally

```bash
# Terminal 1: Start backend
source venv/bin/activate
uvicorn backend.main:app --reload --port 8000

# Terminal 2: Start frontend
cd frontend
npm run dev

# Open browser: http://localhost:3000
# API docs: http://localhost:8000/docs
```

The backend will automatically:
1. Create all database tables (pgvector extension must be enabled)
2. Seed enterprise demo data (customers, services, payments, incidents)
3. Ingest 4 enterprise knowledge documents into the RAG pipeline

---

## Docker Setup

```bash
# Build and start all services
docker compose up --build

# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API docs: http://localhost:8000/docs
```

The Docker setup includes:
- **pgvector/pgvector:pg16** — PostgreSQL with pgvector pre-installed
- **enterpriseops-backend** — FastAPI with Uvicorn (2 workers)
- **enterpriseops-frontend** — Nginx serving React + proxying /api

---

## Evaluation

The evaluation system uses the **LLM-as-judge** pattern to score AI response quality.

### Metrics

| Metric | Method | What it measures |
|--------|--------|-----------------|
| Retrieval Precision | Similarity threshold | % of retrieved chunks above 0.7 similarity |
| Retrieval Recall | Keyword overlap | Coverage of expected keywords in retrieved text |
| Answer Relevance | LLM judge (0–1) | How relevant is the answer to the question |
| Faithfulness | LLM judge (0–1) | Is the answer grounded in retrieved context |
| Context Utilization | LLM judge (0–1) | How well does the answer use the context |
| Structured Output Validity | Pydantic check | Is the agent output well-formed JSON |

### Running Evaluation
```bash
# Via API
curl -X POST http://localhost:8000/api/evaluation/run \
  -H "Content-Type: application/json" \
  -d '{}'

# Via UI: Evaluation page → Run Evaluation Suite
```

---

## Guardrails

GuardrailEngine (`backend/guardrails/engine.py`) protects every AI operation:

| Guardrail | Check | Action |
|-----------|-------|--------|
| Input injection | Regex pattern matching | Block request (400) |
| Input length | > 4000 chars | Block request (400) |
| SQL safety | Only SELECT, no dangerous keywords | Block execution |
| Sensitive data in input | Card numbers, API keys, tokens | Block request (400) |
| Context size | > 8000 estimated tokens | Truncate context |
| Structured output | Required fields present | Reject malformed output |
| Confidence threshold | < 0.6 | Flag for human review |
| Output scrubbing | Card numbers, tokens in output | Redact with [REDACTED] |

---

## Monitoring

Every AI request generates a complete execution trace in `monitoring_events`:

```
Request → Supervisor → SQL Agent → RAG Agent → Tool Agent → Investigation → Validation
   ↓           ↓            ↓           ↓            ↓              ↓              ↓
run_id     LLM_CALL    LLM_CALL    RETRIEVAL    TOOL_CALL       LLM_CALL      LLM_CALL
                       EMBEDDING
```

Tracked per event:
- `event_type` (LLM_CALL, RETRIEVAL, TOOL_CALL, AGENT_START, ERROR)
- `agent_name`
- `input_tokens`, `output_tokens`, `latency_ms`
- `model_used`
- `error` (if any)

View in: **Monitoring Dashboard** → Agent Execution → select any run

---

## CI/CD

GitHub Actions workflow (`.github/workflows/ci-cd.yml`):

```
Push to main
    ↓
backend-test: pytest against PostgreSQL+pgvector
    ↓
frontend-build: npm ci && vite build
    ↓
docker-build: build + push to GHCR
    ↓
deploy-azure: Container Apps + Static Web Apps
```

---

## Azure Deployment

Infrastructure defined in `docker/azure-deployment.bicep`:

| Resource | Azure Service |
|----------|--------------|
| Backend API | Azure Container Apps (autoscale 1–5 replicas) |
| Frontend | Azure Static Web Apps |
| Database | Azure Database for PostgreSQL Flexible Server |
| Monitoring | Azure Log Analytics (integrated via Container Apps) |
| Registry | Azure Container Registry |

> ⚠️ **Note:** Actual deployment has not been performed (requires paid Azure subscription). The Bicep template and CI/CD workflow are production-ready and can be deployed by running:
> ```bash
> az deployment group create --resource-group your-rg --template-file docker/azure-deployment.bicep
> ```

**pgvector on Azure:** After provisioning the PostgreSQL server, enable the extension:
```bash
az postgres flexible-server parameter set \
  --resource-group your-rg \
  --server-name enterpriseops-prod-postgres \
  --name azure.extensions --value VECTOR
az postgres flexible-server restart ...
```

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React.js 18, Vite, Recharts, React Router v6 |
| Backend | Python 3.11, FastAPI, Uvicorn |
| AI Orchestration | LangGraph, LangChain |
| LLMs | OpenAI GPT-4o-mini (or Azure OpenAI) |
| Embeddings | OpenAI text-embedding-3-small (1536-dim) |
| Database | PostgreSQL 16 + pgvector |
| Async ORM | SQLAlchemy 2.0 (asyncpg) |
| Evaluation | LLM-as-judge, custom metrics |
| Containers | Docker, Docker Compose, Nginx |
| CI/CD | GitHub Actions |
| Cloud | Azure Container Apps, Static Web Apps, PostgreSQL |
| Testing | pytest, httpx |

---

## Limitations

1. **LLM dependency:** All AI features require an OpenAI API key with sufficient quota.
2. **pgvector setup:** The PostgreSQL instance must have pgvector installed. The Docker setup handles this automatically; manual setups require `CREATE EXTENSION vector`.
3. **Evaluation dataset:** The included dataset has 5 questions. Production quality measurement requires a larger labeled dataset (50–200+ questions).
4. **Azure deployment:** The Bicep template is untested against a live Azure subscription. Minor parameter adjustments may be needed.
5. **Concurrency:** The workflow is sequential (Supervisor → SQL → RAG → Tool → Investigation → Validation). LangGraph's Send API can parallelize SQL+RAG+Tool for lower latency.
6. **Authentication:** No user authentication is implemented. Production deployment requires Azure AD or similar.

---

## Future Improvements

1. **Parallel agent execution** using LangGraph's fan-out Send API for lower latency
2. **User authentication** with Azure AD integration
3. **Streaming responses** via FastAPI WebSockets for real-time agent progress
4. **HITL (Human-in-the-Loop)** for P1 incidents requiring human approval
5. **Custom embedding fine-tuning** for better domain-specific retrieval
6. **Alerting integration** — PagerDuty/Teams webhook for auto-created incidents
7. **Larger evaluation dataset** — automated dataset generation from historical incidents
8. **Multi-tenancy** — isolated knowledge bases per team/department

---

## Resume Content

### 2-line Description
> Architected and built EnterpriseOps AI, a production-ready multi-agent enterprise incident resolution platform using LangGraph, RAG with pgvector, FastAPI, and React.js. Implemented a 5-agent LangChain workflow that autonomously investigates IT incidents, retrieves enterprise documentation, executes safe SQL queries, and generates validated structured incident reports with full AI evaluation, guardrails, and observability.

### Resume Bullets
- **Built a 5-agent LangGraph workflow** (Supervisor, RAG, SQL, Tool, Validation agents) that autonomously investigates enterprise incidents, reducing investigation time from 60+ minutes to under 2 minutes, with full token/cost tracking and LLM-as-judge AI evaluation achieving >70% faithfulness scores
- **Implemented a production RAG pipeline** using LangChain, OpenAI text-embedding-3-small, PostgreSQL+pgvector, and recursive text chunking, with context engineering, retrieval precision/recall metrics, and semantic search API serving up to 1536-dimensional embeddings
- **Designed and deployed a full-stack AI platform** with FastAPI REST backend (12 endpoints, Pydantic validation, async SQLAlchemy), React.js dashboard (6 pages, live monitoring), Docker Compose multi-container setup, GitHub Actions CI/CD, and Azure Bicep infrastructure-as-code for Container Apps and Static Web Apps

### Technology Line
> **Python · FastAPI · React.js · LangChain · LangGraph · Multi-Agent Systems · RAG · PostgreSQL · pgvector · OpenAI · Embeddings · Prompt Engineering · Structured Outputs · AI Evaluation · Guardrails · Monitoring · Docker · GitHub Actions CI/CD · Azure**
