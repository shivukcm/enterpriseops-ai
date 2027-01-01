# EnterpriseOps AI

Multi-Agent Enterprise Operations & Incident Resolution Platform

An AI-powered enterprise operations platform that combines multi-agent orchestration, Retrieval-Augmented Generation (RAG), SQL analytics, and evidence-grounded incident investigation.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Business Problem](#2-business-problem)
3. [Project Objectives](#3-project-objectives)
4. [Features](#4-features)
5. [System Architecture](#5-system-architecture)
6. [Multi-Agent Architecture](#6-multi-agent-architecture)
7. [Agent Responsibilities](#7-agent-responsibilities)
8. [Database Architecture](#8-database-architecture)
9. [Dataset Sources](#9-dataset-sources)
10. [RAG Architecture](#10-rag-architecture)
11. [SQL Intelligence Pipeline](#11-sql-intelligence-pipeline)
12. [Incident Investigation Workflow](#12-incident-investigation-workflow)
13. [Confidence Scoring](#13-confidence-scoring)
14. [API Documentation](#14-api-documentation)
15. [Project Structure](#15-project-structure)
16. [Technology Stack](#16-technology-stack)
17. [Environment Variables](#17-environment-variables)
18. [Installation and Setup](#18-installation-and-setup)
19. [Database Setup](#19-database-setup)
20. [Data Ingestion](#20-data-ingestion)
21. [Running Locally](#21-running-locally)
22. [Docker Deployment](#22-docker-deployment)
23. [Evaluation Framework](#23-evaluation-framework)
24. [Guardrails and Security](#24-guardrails-and-security)
25. [Monitoring and Observability](#25-monitoring-and-observability)
26. [CI/CD Pipeline](#26-cicd-pipeline)
27. [AWS Deployment](#27-aws-deployment)
28. [Limitations](#28-limitations)
29. [Future Improvements](#29-future-improvements)

---

## 1. Project Overview

EnterpriseOps AI is a full-stack, multi-agent enterprise operations platform designed to investigate business and operational problems using structured transactional data and unstructured technical documentation.

The platform uses LangGraph to orchestrate specialized AI agents that independently perform different investigation tasks.

Instead of manually querying databases, searching documentation, and correlating information, users can submit natural-language queries.

### Example Query

> "Investigate payment-related issues and identify unusual transaction patterns in the available business data."

### System Workflow

1. The Supervisor Agent understands and classifies the request.
2. The SQL Agent generates and executes validated SQL queries against PostgreSQL.
3. The RAG Agent retrieves relevant technical documentation using pgvector.
4. The Tool Agent executes authorized read-only operational tools.
5. The Investigation Agent correlates the collected evidence.
6. The Validation Agent checks the report against the available evidence.
7. The system generates a structured investigation report.

### Expected Output

* Investigation summary
* Relevant transactional metrics
* Identified anomalies
* Supporting database records
* Relevant documentation references
* Potential causes
* Confidence score
* Recommended next steps

> **Important:** The platform distinguishes between observed facts, analytical findings, and hypothetical explanations. It does not claim that a correlation establishes causation.

---

## 2. Business Problem

Enterprise operations teams frequently work with information distributed across multiple systems.

When an operational issue occurs, analysts must:

* Retrieve information from transactional databases.
* Analyze customer and payment records.
* Search technical documentation.
* Identify unusual patterns.
* Correlate findings from different sources.
* Prepare investigation reports.

This process can be time-consuming and requires knowledge of SQL, business systems, and technical documentation.

EnterpriseOps AI demonstrates how an AI-powered multi-agent architecture can assist with these activities through a unified investigation workflow.

---

## 3. Project Objectives

The primary objectives are:

1. Build a multi-agent system using LangGraph.
2. Enable natural-language querying of structured business databases.
3. Implement a RAG pipeline for technical documentation.
4. Integrate authorized operational tools.
5. Generate evidence-grounded investigation reports.
6. Validate generated responses against retrieved evidence.
7. Track token consumption, execution time, and estimated API costs.
8. Evaluate retrieval and response quality.
9. Provide a React-based enterprise monitoring dashboard.
10. Deploy the application using Docker and cloud infrastructure.

---

## 4. Features

| Feature | Implementation |
|---------|---------------|
| Multi-Agent Architecture | LangGraph supervisor and specialized agents |
| Natural Language SQL | Natural language to validated SQL |
| Transaction Analytics | PostgreSQL with Olist dataset |
| Financial Transaction Analysis | Separate PaySim dataset |
| RAG Pipeline | LangChain and pgvector |
| Document Processing | Recursive text splitting |
| Semantic Search | Embeddings and cosine similarity |
| Tool Integration | Authorized read-only operational tools |
| Incident Investigation | Evidence correlation and report generation |
| Structured Outputs | Pydantic validation |
| Guardrails | Input, SQL, context and output validation |
| AI Evaluation | LLM-as-judge and retrieval metrics |
| Monitoring | Execution traces and agent events |
| Cost Tracking | Token usage and estimated API costs |
| Frontend Dashboard | React.js |
| Backend API | FastAPI |
| Containerization | Docker Compose |
| CI/CD | GitHub Actions |

---

## 5. System Architecture

```mermaid
graph TD
    A[React Frontend] --> B[FastAPI Backend]
    B --> C[LangGraph Supervisor]
    C --> D[SQL Agent]
    C --> E[RAG Agent]
    C --> F[Tool Agent]
    D --> G[(PostgreSQL)]
    E --> H[Embedding Model]
    H --> I[pgvector]
    I --> G
    F --> J[Approved Read-Only Tools]
    D --> K[Investigation Agent]
    E --> K
    F --> K
    K --> L[Validation Agent]
    L --> M[Structured Incident Report]
    B --> N[Monitoring]
    B --> O[Cost Tracking]
    N --> G
    O --> G
```

### Architecture Layers

**Frontend Layer** — React dashboard for submitting investigations, viewing reports, monitoring agent execution, and reviewing evaluation results.

**Backend Layer** — FastAPI handles HTTP requests, authentication boundaries, request validation, orchestration, and database interactions.

**Orchestration Layer** — LangGraph coordinates specialized agents and manages the execution state.

**Intelligence Layer** — Includes SQL generation, RAG retrieval, tool execution, investigation, and validation.

**Data Layer** — PostgreSQL stores transactional datasets, financial transaction samples, document embeddings, and application execution records.

---

## 6. Multi-Agent Architecture

```mermaid
graph TD
    A[User Query]
    A --> B[Supervisor Agent]
    B --> C[SQL Agent]
    B --> D[RAG Agent]
    B --> E[Tool Agent]
    C --> F[Investigation Agent]
    D --> F
    E --> F
    F --> G[Validation Agent]
    G --> H[Final Report]
```

The current implementation executes evidence-gathering agents sequentially. LangGraph manages the shared workflow state and passes relevant evidence between agents.

| Agent | Responsibility | Output |
|-------|---------------|--------|
| Supervisor | Understands and classifies the query | Investigation plan |
| SQL Agent | Analyzes structured business data | SQL results and metrics |
| RAG Agent | Searches technical documentation | Retrieved evidence |
| Tool Agent | Executes approved operational tools | Tool results |
| Investigation Agent | Correlates available evidence | Investigation report |
| Validation Agent | Checks report against evidence | Validation result |

---

## 7. Agent Responsibilities

### 7.1 Supervisor Agent

Responsible for understanding the user's request.

* Classify the investigation query.
* Identify the required information sources.
* Decide which agents need to execute.
* Manage the shared workflow context.
* Route the investigation through the appropriate agents.

### 7.2 SQL Agent

Converts natural-language questions into SQL queries.

**Example:**

User: "How many orders were successfully delivered?"

Generated SQL:

```sql
SELECT
    order_status,
    COUNT(*) AS total_orders
FROM orders
GROUP BY order_status;
```

Responsibilities:

* Understand business questions.
* Generate SQL queries.
* Validate generated SQL.
* Execute read-only queries.
* Interpret query results.
* Return structured evidence.

The SQL Agent primarily operates on the Olist transactional database.

### 7.3 RAG Agent

Retrieves relevant information from the enterprise knowledge base.

* Convert user queries into embeddings.
* Perform semantic similarity searches.
* Retrieve relevant document chunks.
* Apply similarity thresholds.
* Construct context for the LLM.
* Generate source-grounded responses.

### 7.4 Tool Agent

Executes approved operational tools.

Examples:

* Database statistics.
* Transaction summaries.
* Dataset health checks.
* Document availability checks.

All tools operate under explicit authorization rules. The initial implementation uses read-only tools.

### 7.5 Investigation Agent

Combines evidence from the SQL, RAG, and Tool Agents.

* Correlate findings.
* Identify unusual patterns.
* Separate observations from hypotheses.
* Identify possible contributing factors.
* Generate structured investigation reports.

### 7.6 Validation Agent

Checks whether the generated report is supported by the collected evidence.

* Verify important claims.
* Identify unsupported statements.
* Check source references.
* Evaluate evidence coverage.
* Generate a confidence assessment.
* Flag low-confidence reports for human review.

---

## 8. Database Architecture

The platform uses PostgreSQL as its primary database.

The database is divided into four logical areas:

1. Transactional business data.
2. Financial transaction data.
3. Knowledge base and document embeddings.
4. Application monitoring and evaluation data.

### 8.1 Olist Transactional Database

The Olist Brazilian E-Commerce dataset is the primary transactional dataset. It contains real historical e-commerce records.

| Table | Description |
|-------|-------------|
| customers | Customer information |
| orders | Order information |
| order_items | Products associated with orders |
| order_payments | Payment information |
| order_reviews | Customer reviews |
| products | Product information |
| sellers | Seller information |
| geolocation | Geographic information |
| product_category_name_translation | Product category translations |

**Example Queries:**

Customers → Orders:
```sql
SELECT
    c.customer_id,
    COUNT(o.order_id) AS total_orders
FROM customers c
JOIN orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id;
```

Orders → Payments:
```sql
SELECT
    order_id,
    SUM(payment_value) AS total_payment
FROM order_payments
GROUP BY order_id;
```

Orders → Order Items → Products:
```sql
SELECT
    p.product_category_name,
    SUM(oi.price) AS total_revenue
FROM order_items oi
JOIN products p ON oi.product_id = p.product_id
GROUP BY p.product_category_name
ORDER BY total_revenue DESC;
```

### 8.2 PaySim Financial Transaction Database

PaySim is a separate synthetic financial transaction dataset. It is not part of the Olist relational schema.

It is used to demonstrate financial transaction analysis and unusual transaction patterns.

| Column | Description |
|--------|-------------|
| step | Simulation time step |
| type | Transaction type |
| amount | Transaction amount |
| nameOrig | Originating account |
| oldbalanceOrg | Original account balance |
| newbalanceOrig | Updated account balance |
| nameDest | Destination account |
| oldbalanceDest | Original destination balance |
| newbalanceDest | Updated destination balance |
| isFraud | Fraud indicator |
| isFlaggedFraud | Flagged transaction indicator |

PaySim can support investigations such as:

* Unusual transaction amounts.
* Transaction type distributions.
* Fraud-labelled transaction analysis.
* Balance inconsistencies.
* Transaction volume anomalies.

The PaySim dataset is maintained separately to avoid creating false relationships with Olist customers, orders, or payments.

### 8.3 Knowledge Base Tables

| Table | Description |
|-------|-------------|
| documents | Document title, type, category, content, processing status |
| document_chunks | Extracted text chunks, embeddings, token count, source metadata |

Relationship: `documents` 1:N `document_chunks`

### 8.4 Application Monitoring Tables

| Table | Description |
|-------|-------------|
| agent_runs | Execution information for each investigation |
| monitoring_events | Individual execution events |
| tool_calls | Operational tool execution records |
| evaluation_results | AI evaluation results |

---

## 9. Dataset Sources

The project uses multiple datasets for different purposes.

| Dataset | Source | Location | Purpose |
|---------|--------|----------|---------|
| Olist E-Commerce | Public dataset | `data/transactions/` | Primary transactional database |
| Stripe Payment Errors | Stripe documentation | `data/knowledge_base/` | Technical knowledge base |
| PaySim | Synthetic financial dataset | `data/seed/` | Financial transaction analysis |
| RAGBench TechQA | RAGBench benchmark | `data/evaluation/` | RAG evaluation |

### Expected File Layout

```
data/
├── transactions/
│   ├── olist_customers_dataset.csv
│   ├── olist_orders_dataset.csv
│   ├── olist_order_items_dataset.csv
│   ├── olist_order_payments_dataset.csv
│   ├── olist_order_reviews_dataset.csv
│   ├── olist_products_dataset.csv
│   ├── olist_sellers_dataset.csv
│   ├── olist_geolocation_dataset.csv
│   └── product_category_name_translation.csv
├── knowledge_base/
│   └── stripe_payment_error_codes.md
├── seed/
│   ├── PS_20174392719_1491204439457_log.csv
│   └── sample_transactions.json
├── evaluation/
│   ├── ragbench_techqa.parquet
│   └── evaluation_dataset.json
└── scripts/
    ├── ingest_paysim.py
    ├── ingest_documents.py
    └── prepare_evaluation.py
```

The original RAGBench Parquet file is converted into JSON for the evaluation pipeline.

PaySim records remain separate from the Olist transactional database.

Any manually generated incidents or service degradation scenarios are explicitly labelled as synthetic demonstration data.

---

## 10. RAG Architecture

The platform uses Retrieval-Augmented Generation to provide technical knowledge to the investigation agents.

### Document Ingestion

```mermaid
graph TD
    A[Technical Documents]
    A --> B[Document Loader]
    B --> C[Text Cleaning]
    C --> D[Recursive Text Splitter]
    D --> E[Embedding Generation]
    E --> F[(PostgreSQL + pgvector)]
```

### Retrieval Pipeline

```mermaid
graph TD
    A[User Query]
    A --> B[Query Embedding]
    B --> C[Vector Similarity Search]
    C --> D[Top-K Documents]
    D --> E[Similarity Filtering]
    E --> F[Context Construction]
    F --> G[LLM]
    G --> H[Grounded Answer]
```

| Parameter | Value |
|-----------|-------|
| Chunk Size | 1000 characters |
| Chunk Overlap | 200 characters |
| Retrieval | Top-K similarity search |
| Similarity Metric | Cosine similarity |
| Context Budget | 3000 tokens |

### Context Engineering

The RAG pipeline implements:

* Source-aware document chunks.
* Document metadata preservation (including `source` and `is_internal` flags).
* Context size restrictions.
* Similarity threshold filtering.
* Source attribution.
* Evidence-based response generation.

Stripe documentation is clearly labeled as external third-party documentation (`is_internal: false`), not internal company policy.

The embedding model and vector dimensions must remain consistent between document ingestion and query retrieval.

---

## 11. SQL Intelligence Pipeline

The SQL Agent provides natural-language access to structured business information.

### Workflow

```
User Question
      |
      v
Natural Language Understanding
      |
      v
SQL Generation
      |
      v
SQL Validation
      |
      v
Read-Only Execution
      |
      v
Result Processing
      |
      v
Natural Language Explanation
```

### Example Questions

* How many orders were placed?
* Which product categories generate the highest revenue?
* What are the most common payment types?
* Which states have the highest order volumes?
* What is the average order value?
* Which orders have delayed deliveries?
* What percentage of orders were cancelled?

### SQL Safety

The SQL execution layer implements:

* SELECT-only query restrictions.
* Query validation.
* Table allowlisting.
* Parameterized execution where applicable.
* Query timeouts.
* Restricted database permissions.

The SQL Agent cannot modify transactional records.

---

## 12. Incident Investigation Workflow

The investigation workflow combines evidence from multiple sources.

### Example

**User:** "Analyze payment activity and identify unusual transaction patterns."

**Execution:**

| Step | Agent | Action |
|------|-------|--------|
| 1 | Supervisor | Classifies the request and prepares the investigation plan. |
| 2 | SQL Agent | Analyzes Olist payment records. |
| 3 | RAG Agent | Retrieves relevant Stripe payment error documentation. |
| 4 | Tool Agent | Checks approved operational statistics and available dataset information. |
| 5 | Investigation Agent | Combines the available evidence. |
| 6 | Validation Agent | Checks the report against the retrieved evidence. |
| 7 | Final Response | Produces an investigation report. |

**Example Output Structure:**

```json
{
    "investigation_summary": "...",
    "observations": [],
    "evidence": [],
    "potential_causes": [],
    "recommendations": [],
    "confidence_score": 0.0,
    "validation_status": "..."
}
```

The example illustrates the output structure, not a guaranteed finding.

The system must not infer that a Stripe error documented in the knowledge base occurred in an Olist transaction unless the underlying transaction data actually contains supporting evidence.

---

## 13. Confidence Scoring

The Investigation Agent calculates a deterministic confidence score (0.0–1.0) based on the quantity and quality of available evidence, rather than using a hardcoded value.

### Calculation Heuristics

| Component | Contribution |
|-----------|-------------|
| Baseline | 0.10 |
| SQL evidence present | +0.30 |
| RAG evidence present | +0.30 |
| Tool evidence present | +0.30 |
| 2+ sources corroborated | +0.10 |
| 3 sources corroborated | +0.10 |
| Analysis findings present | +0.10 |
| **Maximum** | **1.00** |

### Examples

| Evidence Scenario | Confidence |
|-------------------|------------|
| No evidence | 0.10 |
| SQL only | 0.40 |
| SQL + RAG | 0.80 |
| SQL + RAG + Tool | 1.00 |
| All sources + analysis | 1.00 (capped) |

The `evidence_sources` metadata is included in the output for transparency:

```json
{
    "confidence_score": 0.80,
    "evidence_sources": {
        "sql": 1,
        "rag": 1,
        "tool": 0,
        "analysis": false
    }
}
```

---

## 14. API Documentation

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Platform health check |
| POST | `/api/investigate` | Start investigation |
| GET | `/api/investigate/runs` | List investigations |
| GET | `/api/investigate/runs/{run_id}` | Retrieve investigation details |
| POST | `/api/knowledge/upload` | Upload knowledge documents |
| POST | `/api/knowledge/search` | Semantic document search |
| GET | `/api/knowledge/documents` | List documents |
| POST | `/api/sql/analyze` | Natural-language SQL analysis |
| GET | `/api/monitoring/events` | Retrieve monitoring events |
| GET | `/api/monitoring/stats` | Monitoring statistics |
| GET | `/api/cost/summary` | Token and cost summary |
| POST | `/api/evaluation/run` | Execute evaluation |
| GET | `/api/evaluation/results` | Evaluation history |

Interactive API documentation: `http://localhost:8000/docs`

---

## 15. Project Structure

```
EnterpriseOps-AI/
├── backend/
│   ├── agents/
│   │   ├── investigation/
│   │   │   ├── agent.py
│   │   │   └── __init__.py
│   │   ├── analysis/
│   │   │   └── agent.py
│   │   ├── rag/
│   │   │   └── agent.py
│   │   ├── prompts.py
│   │   └── workflow.py
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── seed.py
│   ├── rag/
│   │   └── pipeline.py
│   ├── tools/
│   │   └── registry.py
│   ├── guardrails/
│   │   └── engine.py
│   ├── evaluation/
│   │   └── evaluator.py
│   ├── monitoring/
│   │   └── tracker.py
│   ├── api/
│   │   └── routes.py
│   └── main.py
├── scripts/
│   ├── ingest_paysim.py
│   ├── ingest_documents.py
│   └── prepare_evaluation.py
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── api/
│   │   └── App.jsx
│   └── package.json
├── data/
│   ├── transactions/
│   ├── knowledge_base/
│   ├── seed/
│   ├── evaluation/
│   └── scripts/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 16. Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React.js, Vite |
| Backend | Python, FastAPI |
| AI Orchestration | LangGraph |
| LLM Framework | LangChain |
| LLM Provider | NVIDIA NIM |
| Embeddings | Configurable embedding model |
| Vector Database | PostgreSQL + pgvector |
| Relational Database | PostgreSQL |
| ORM | SQLAlchemy |
| Data Processing | Pandas, NumPy |
| Evaluation | LLM-as-judge, custom metrics |
| Validation | Pydantic |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions |
| Cloud | AWS |
| Testing | pytest, httpx |

---

## 17. Environment Variables

Create a `.env` file in the project root. **Never commit `.env` or API keys to GitHub.**

```env
# ── NVIDIA AI Engine ────────────
NVIDIA_API_KEY=your-nvidia-api-key
NVIDIA_LLM_MODEL=nvidia/nemotron-3-super-120b-a12b
NVIDIA_EMBEDDING_MODEL=nvidia/nemotron-3.5-embed-1b
EMBEDDING_DIMENSIONS=2048
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1

# ── Database ────────────────────
DATABASE_URL=postgresql+asyncpg://enterpriseops:enterpriseops@localhost:5432/enterpriseops_db
POSTGRES_USER=enterpriseops
POSTGRES_PASSWORD=enterpriseops
POSTGRES_DB=enterpriseops_db

# ── Application ─────────────────
DEBUG=false
LOG_LEVEL=INFO
SECRET_KEY=

# ── Network & CORS ──────────────
CORS_ORIGINS=["http://localhost:3000","http://localhost:5173","http://localhost:8000","http://127.0.0.1:3000","http://127.0.0.1:8000"]

# ── Data Paths ──────────────────
ORDERS_DATA_PATH=data/transactions/olist_orders_dataset.csv
PAYMENTS_DATA_PATH=data/transactions/olist_order_payments_dataset.csv
ORDER_ITEMS_DATA_PATH=data/transactions/olist_order_items_dataset.csv
CUSTOMERS_DATA_PATH=data/transactions/olist_customers_dataset.csv
PRODUCTS_DATA_PATH=data/transactions/olist_products_dataset.csv
CATEGORY_TRANSLATION_PATH=data/transactions/product_category_name_translation.csv
KNOWLEDGE_BASE_PATH=data/knowledge_base/
EVALUATION_DATASET_PATH=data/evaluation_dataset.json
SAMPLE_TRANSACTIONS_PATH=data/seed/sample_transactions.json
```

Copy `.env.example` to `.env` and fill in your own values.

---

## 18. Installation and Setup

### Prerequisites

* Python 3.11+
* Node.js 20+
* PostgreSQL 16
* pgvector extension
* Git
* NVIDIA API key



## 19. Database Setup

Create the database named in `DATABASE_URL` (the default is `enterpriseops_db`), then enable pgvector in that database. The pgvector server files must be installed for the same PostgreSQL major version that is running.

```bash
psql -h localhost -U enterpriseops -d enterpriseops_db
```

At the `psql` prompt, run:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
SELECT '[1,2]'::vector;
```

If you use different database credentials or a different database name, change the command to match `DATABASE_URL` in `.env`. The backend creates its application tables automatically at startup; the Olist seed and document-ingestion commands populate the data afterward.

### Database Separation

```
PostgreSQL
    |
    ├── Olist Transactional Tables
    |
    ├── PaySim Transaction Tables
    |
    ├── Knowledge Base Tables
    |
    ├── Agent Execution Tables
    |
    ├── Monitoring Tables
    |
    └── Evaluation Tables
```

The Olist and PaySim datasets must not be joined using invented customer or transaction relationships.

---

## 20. Data Ingestion

### Olist Ingestion

```bash
python -m backend.database.seed
```

The ingestion process:

1. Reads Olist CSV files.
2. Validates required columns.
3. Handles missing values and duplicates.
4. Converts date columns.
5. Preserves source identifiers.
6. Loads records into PostgreSQL.
7. Validates record counts and relationships.
8. Prevents duplicates on re-execution.

### PaySim Ingestion

```bash
python scripts/ingest_paysim.py
```

Converts the PaySim CSV into `data/seed/sample_transactions.json` — a representative sample (50 records: 25 fraud, 25 non-fraud) preserved separately from Olist data.

### Knowledge Base Ingestion

```bash
python scripts/ingest_documents.py
```

Reads markdown documents from `data/knowledge_base/` and ingests them into PostgreSQL + pgvector via the RAG pipeline. Each document is split into chunks, embedded, and stored with source metadata for citation.

### Evaluation Dataset Preparation

```bash
python scripts/prepare_evaluation.py
```

Converts the RAGBench TechQA Parquet file into `data/evaluation_dataset.json` for use by the evaluation pipeline.

---

## 21. Running Locally

### Backend

```bash
source venv/bin/activate
uvicorn backend.main:app --reload --port 8000
```

### Frontend

Open another terminal:

```bash
cd frontend
npm run dev
```

### Access Application

* Frontend: `http://localhost:3000`
* Backend: `http://localhost:8000`
* API Documentation: `http://localhost:8000/docs`

---

## 22. Docker Deployment

```bash
# Build and start
docker compose up --build

# Stop
docker compose down

# Remove containers and volumes
docker compose down -v
```

| Service | Responsibility |
|---------|---------------|
| PostgreSQL | Transactional and application database |
| Backend | FastAPI and LangGraph |
| Frontend | React application served through Nginx |

The PostgreSQL container uses a pgvector-enabled image.

---

## 23. Evaluation Framework

The platform evaluates retrieval quality and generated response quality using a combination of deterministic metrics and LLM-as-judge evaluation.

| Metric | Method | Purpose |
|--------|--------|---------|
| Retrieval Precision | Similarity threshold | Measures relevant retrieved chunks |
| Retrieval Recall | Expected evidence coverage | Measures retrieval completeness |
| Answer Relevance | LLM judge | Measures question-answer relevance |
| Faithfulness | LLM judge | Measures grounding in retrieved context |
| Context Utilization | LLM judge | Measures context usage |
| Structured Output Validity | Pydantic | Validates output structure |

### Running Evaluation

```bash
curl -X POST http://localhost:8000/api/evaluation/run \
  -H "Content-Type: application/json" \
  -d '{}'
```

The evaluation dataset is based on the prepared RAGBench TechQA records (`data/evaluation_dataset.json`). Results are stored in PostgreSQL.

A larger, manually reviewed evaluation set is required for reliable production-level quality assessment.

---

## 24. Guardrails and Security

The Guardrail Engine protects AI operations against unsafe inputs and unsupported execution.

| Guardrail | Implementation |
|-----------|---------------|
| Input Validation | Request schema validation |
| Prompt Injection | Pattern-based checks |
| Input Length | Maximum character limit |
| SQL Safety | SELECT-only execution |
| Table Authorization | Database table allowlisting |
| Sensitive Information | Detection and output redaction |
| Context Management | Token budget enforcement |
| Structured Output | Pydantic validation |
| Confidence Assessment | Low-confidence report flagging |
| Tool Authorization | Approved tool allowlist |

### Database Security

* Use a restricted database account for AI-generated SQL.
* Prevent INSERT, UPDATE, and DELETE operations.
* Apply query timeouts.
* Restrict access to approved tables.
* Avoid exposing database credentials to the LLM.

Guardrails reduce risk but do not guarantee complete protection against prompt injection or malicious inputs.

---

## 25. Monitoring and Observability

Every investigation generates an execution trace.

```
User Request
     |
     v
Supervisor Agent
     |
     v
SQL Agent
     |
     v
RAG Agent
     |
     v
Tool Agent
     |
     v
Investigation Agent
     |
     v
Validation Agent
     |
     v
Final Response
```

### Tracked Information

* Investigation ID.
* Agent name.
* Event type.
* Model used.
* Input tokens.
* Output tokens.
* Execution latency.
* Tool execution status.
* Retrieval information.
* Errors.
* Estimated API cost.

### Dashboard

The React dashboard provides access to:

* Investigation history.
* Agent execution traces.
* Token consumption.
* Cost summaries.
* Retrieval performance.
* Evaluation results.

---

## 26. CI/CD Pipeline

GitHub Actions automates testing and deployment workflows.

```mermaid
graph TD
    A[Push to GitHub]
    A --> B[Backend Tests]
    B --> C[Frontend Build]
    C --> D[Docker Build]
    D --> E[Push Images to Amazon ECR]
    E --> F[Deploy ECS Services]
```

### Pipeline Activities

1. Install backend dependencies.
2. Execute backend tests.
3. Build React frontend.
4. Build Docker images.
5. On pushes to `main`, push images to Amazon ECR and redeploy ECS services.

AWS deployment requires separately provisioned infrastructure and configured GitHub Actions secrets and variables.

---

## 27. AWS Deployment

| Component | AWS Service |
|-----------|---------------|
| Backend | Amazon ECS on Fargate |
| Frontend | Amazon ECS on Fargate |
| Database | PostgreSQL on Amazon RDS or another reachable PostgreSQL service |
| Container Registry | Amazon ECR |
| CI/CD | GitHub Actions |

Before enabling the workflow, provision:

* An AWS ECS cluster and backend/frontend services, with task definitions that use the ECR repositories `enterpriseops-backend:latest` and `enterpriseops-frontend:latest`.
* The two ECR repositories, a network load balancer/application load balancer as appropriate, and network/security-group access.
* ECS service discovery so the frontend container can resolve the backend as `backend:8000` (matching `frontend/nginx.conf`).
* Database connectivity and the application environment variables in the backend task definition. Keep credentials in AWS Secrets Manager or ECS secrets, not in GitHub variables.
* An AWS IAM role trusted by GitHub Actions OIDC with least-privilege ECR push and ECS update permissions.

Configure these GitHub Actions values in the `production` environment:

| Name | Type | Purpose |
|------|------|---------|
| `AWS_ROLE_TO_ASSUME` | Secret | IAM role ARN for GitHub OIDC |
| `AWS_REGION` | Variable | AWS region containing the ECR repositories and ECS cluster |
| `AWS_ECS_CLUSTER` | Variable | ECS cluster name |
| `AWS_ECS_BACKEND_SERVICE` | Variable | Existing backend ECS service name |
| `AWS_ECS_FRONTEND_SERVICE` | Variable | Existing frontend ECS service name |

On pushes to `main`, the workflow builds and pushes `latest` and commit-SHA images, then forces new deployments of both services. The task definitions must refer to the `latest` ECR tags for the force-new-deployment step to pick up the new images. A successful CI workflow does not establish that a live deployment has been completed unless AWS resources and credentials are configured.

---

## 28. Limitations

1. **Dataset limitations:** Olist contains historical e-commerce records, not live enterprise payment monitoring data.
2. **PaySim limitations:** PaySim is synthetic financial transaction data and is maintained separately from Olist.
3. **Knowledge base limitations:** Stripe documentation provides technical reference material but does not establish that a particular Stripe error occurred in the transactional dataset.
4. **Sequential execution:** The current LangGraph workflow executes evidence-gathering agents sequentially.
5. **LLM dependency:** AI investigation and generation require a configured LLM provider and sufficient API quota.
6. **Evaluation dataset:** A small evaluation dataset cannot establish production-level reliability.
7. **Authentication:** Production deployment requires user authentication and authorization.
8. **External integrations:** Live payment gateways, monitoring platforms, and incident management systems require separate integration adapters.
9. **Synthetic incidents:** Any generated enterprise incidents must remain explicitly labelled as synthetic.

---

## 29. Future Improvements

1. **Parallel Agent Execution:** Use LangGraph fan-out execution to run SQL, RAG, and tool gathering concurrently.
2. **Human-in-the-Loop:** Introduce approval workflows for critical investigation recommendations.
3. **Authentication:** Implement role-based access control.
4. **Real-Time Monitoring:** Integrate external operational monitoring systems.
5. **Streaming Responses:** Display agent execution progress using WebSockets or Server-Sent Events.
6. **Advanced Retrieval:** Implement hybrid search combining semantic and lexical retrieval.
7. **Reranking:** Introduce cross-encoder reranking for improved retrieval relevance.
8. **Advanced Evaluation:** Expand evaluation datasets and introduce regression testing.
9. **Alerting:** Integrate incident notification services.
10. **Multi-Tenancy:** Support isolated knowledge bases and access permissions for different enterprise teams.

---

## Project Summary

EnterpriseOps AI demonstrates how multi-agent orchestration, Retrieval-Augmented Generation, natural-language SQL, and evidence validation can be combined to build an AI-powered enterprise investigation platform.

The system integrates structured e-commerce transaction data (Olist), synthetic financial transaction data (PaySim), and technical documentation (Stripe) into a unified investigation workflow.

By combining LangGraph, LangChain, PostgreSQL, pgvector, FastAPI, and React, the platform provides a foundation for automated business analysis and evidence-grounded operational investigations.

### Core Technologies

Python · FastAPI · React.js · LangChain · LangGraph · Multi-Agent Systems · RAG · PostgreSQL · pgvector · NVIDIA NIM · Embeddings · SQL Intelligence · Prompt Engineering · Structured Outputs · AI Evaluation · Guardrails · Monitoring · Docker · GitHub Actions · AWS