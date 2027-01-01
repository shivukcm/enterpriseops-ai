⬡ EnterpriseOps AI

Multi-Agent Enterprise Operations & Incident Resolution Platform

An AI-powered enterprise operations platform that combines multi-agent orchestration, Retrieval-Augmented Generation (RAG), SQL analytics, and evidence-grounded incident investigation.

⸻

📋 Table of Contents

1. Project Overview
2. Business Problem
3. Project Objectives
4. Features
5. System Architecture
6. Multi-Agent Architecture
7. Agent Responsibilities
8. Database Architecture
9. Dataset Sources
10. RAG Architecture
11. SQL Intelligence Pipeline
12. Incident Investigation Workflow
13. API Documentation
14. Project Structure
15. Technology Stack
16. Environment Variables
17. Installation and Setup
18. Database Setup
19. Data Ingestion
20. Running Locally
21. Docker Deployment
22. Evaluation Framework
23. Guardrails and Security
24. Monitoring and Observability
25. CI/CD Pipeline
26. AWS Deployment
27. Limitations
28. Future Improvements

⸻

1. Project Overview

EnterpriseOps AI is a full-stack, multi-agent enterprise operations platform designed to investigate business and operational problems using structured transactional data and unstructured technical documentation.

The platform uses LangGraph to orchestrate specialized AI agents that independently perform different investigation tasks.

Instead of manually querying databases, searching documentation, and correlating information, users can submit natural-language queries.

Example Query

“Investigate payment-related issues and identify unusual transaction patterns in the available business data.”

System Workflow

1. The Supervisor Agent understands and classifies the request.
2. The SQL Agent generates and executes validated SQL queries against PostgreSQL.
3. The RAG Agent retrieves relevant technical documentation using pgvector.
4. The Tool Agent executes authorized read-only operational tools.
5. The Investigation Agent correlates the collected evidence.
6. The Validation Agent checks the report against the available evidence.
7. The system generates a structured investigation report.

Expected Output

* Investigation summary
* Relevant transactional metrics
* Identified anomalies
* Supporting database records
* Relevant documentation references
* Potential causes
* Confidence score
* Recommended next steps

Important: The platform distinguishes between observed facts, analytical findings, and hypothetical explanations. It does not claim that a correlation establishes causation.

⸻

2. Business Problem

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

⸻

3. Project Objectives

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

⸻

4. Features

Feature	Implementation
Multi-Agent Architecture	LangGraph supervisor and specialized agents
Natural Language SQL	Natural language to validated SQL
Transaction Analytics	PostgreSQL with Olist dataset
Financial Transaction Analysis	Separate PaySim dataset
RAG Pipeline	LangChain and pgvector
Document Processing	Recursive text splitting
Semantic Search	Embeddings and cosine similarity
Tool Integration	Authorized read-only operational tools
Incident Investigation	Evidence correlation and report generation
Structured Outputs	Pydantic validation
Guardrails	Input, SQL, context and output validation
AI Evaluation	LLM-as-judge and retrieval metrics
Monitoring	Execution traces and agent events
Cost Tracking	Token usage and estimated API costs
Frontend Dashboard	React.js
Backend API	FastAPI
Containerization	Docker Compose
CI/CD	GitHub Actions

⸻

5. System Architecture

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

Architecture Layers

Frontend Layer

React dashboard for submitting investigations, viewing reports, monitoring agent execution, and reviewing evaluation results.

Backend Layer

FastAPI handles HTTP requests, authentication boundaries, request validation, orchestration, and database interactions.

Orchestration Layer

LangGraph coordinates specialized agents and manages the execution state.

Intelligence Layer

Includes SQL generation, RAG retrieval, tool execution, investigation, and validation.

Data Layer

PostgreSQL stores transactional datasets, financial transaction samples, document embeddings, and application execution records.

⸻

6. Multi-Agent Architecture

The platform uses a supervisor-based multi-agent architecture.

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

The current implementation executes evidence-gathering agents sequentially.

LangGraph manages the shared workflow state and passes relevant evidence between agents.

Agent Execution

Agent	Responsibility	Output
Supervisor	Understands and classifies the query	Investigation plan
SQL Agent	Analyzes structured business data	SQL results and metrics
RAG Agent	Searches technical documentation	Retrieved evidence
Tool Agent	Executes approved operational tools	Tool results
Investigation Agent	Correlates available evidence	Investigation report
Validation Agent	Checks report against evidence	Validation result

⸻

7. Agent Responsibilities

7.1 Supervisor Agent

The Supervisor Agent is responsible for understanding the user’s request.

Responsibilities:

* Classify the investigation query.
* Identify the required information sources.
* Decide which agents need to execute.
* Manage the shared workflow context.
* Route the investigation through the appropriate agents.

7.2 SQL Agent

The SQL Agent converts natural-language questions into SQL queries.

Example:

User:

“How many orders were successfully delivered?”

Generated SQL:

SELECT
    order_status,
    COUNT(*) AS total_orders
FROM orders
GROUP BY order_status;

Responsibilities:

* Understand business questions.
* Generate SQL queries.
* Validate generated SQL.
* Execute read-only queries.
* Interpret query results.
* Return structured evidence.

The SQL Agent primarily operates on the Olist transactional database.

7.3 RAG Agent

The RAG Agent retrieves relevant information from the enterprise knowledge base.

Responsibilities:

* Convert user queries into embeddings.
* Perform semantic similarity searches.
* Retrieve relevant document chunks.
* Apply similarity thresholds.
* Construct context for the LLM.
* Generate source-grounded responses.

7.4 Tool Agent

The Tool Agent executes approved operational tools.

Examples:

* Database statistics.
* Transaction summaries.
* Dataset health checks.
* Document availability checks.

All tools operate under explicit authorization rules.

The initial implementation uses read-only tools and does not directly connect to live enterprise infrastructure.

7.5 Investigation Agent

The Investigation Agent combines evidence from the SQL, RAG, and Tool Agents.

Responsibilities:

* Correlate findings.
* Identify unusual patterns.
* Separate observations from hypotheses.
* Identify possible contributing factors.
* Generate structured investigation reports.

7.6 Validation Agent

The Validation Agent checks whether the generated report is supported by the collected evidence.

Responsibilities:

* Verify important claims.
* Identify unsupported statements.
* Check source references.
* Evaluate evidence coverage.
* Generate a confidence assessment.
* Flag low-confidence reports for human review.

⸻

8. Database Architecture

The platform uses PostgreSQL as its primary database.

The database is divided into four logical areas:

1. Transactional business data.
2. Financial transaction data.
3. Knowledge base and document embeddings.
4. Application monitoring and evaluation data.

8.1 Olist Transactional Database

The Olist Brazilian E-Commerce dataset is the primary transactional dataset.

It contains real historical e-commerce records.

Main Tables

Table	Description
customers	Customer information
orders	Order information
order_items	Products associated with orders
order_payments	Payment information
order_reviews	Customer reviews
products	Product information
sellers	Seller information
geolocation	Geographic information
product_category_name_translation	Product category translations

Database Relationships

erDiagram
    customers ||--o{ orders : places
    orders ||--o{ order_items : contains
    orders ||--o{ order_payments : has
    orders ||--o{ order_reviews : receives
    products ||--o{ order_items : included_in
    sellers ||--o{ order_items : fulfills
    customers {
        string customer_id PK
        string customer_unique_id
        string customer_zip_code_prefix
        string customer_city
        string customer_state
    }
    orders {
        string order_id PK
        string customer_id FK
        datetime order_purchase_timestamp
        datetime order_approved_at
        datetime order_delivered_carrier_date
        datetime order_delivered_customer_date
        datetime order_estimated_delivery_date
        string order_status
    }
    order_items {
        string order_id FK
        int order_item_id
        string product_id FK
        string seller_id FK
        datetime shipping_limit_date
        float price
        float freight_value
    }
    order_payments {
        string order_id FK
        int payment_sequential
        string payment_type
        int payment_installments
        float payment_value
    }
    products {
        string product_id PK
        string product_category_name
        int product_weight_g
        int product_length_cm
        int product_height_cm
        int product_width_cm
    }
    sellers {
        string seller_id PK
        string seller_city
        string seller_state
    }
    order_reviews {
        string review_id PK
        string order_id FK
        int review_score
        string review_comment_title
        string review_comment_message
    }

Important Database Relationships

Customers → Orders

A customer can place multiple orders.

SELECT
    c.customer_id,
    COUNT(o.order_id) AS total_orders
FROM customers c
JOIN orders o
    ON c.customer_id = o.customer_id
GROUP BY c.customer_id;

Orders → Payments

An order can contain multiple payment records.

SELECT
    order_id,
    SUM(payment_value) AS total_payment
FROM order_payments
GROUP BY order_id;

Orders → Order Items → Products

An order can contain multiple products.

SELECT
    p.product_category_name,
    SUM(oi.price) AS total_revenue
FROM order_items oi
JOIN products p
    ON oi.product_id = p.product_id
GROUP BY p.product_category_name
ORDER BY total_revenue DESC;

8.2 PaySim Financial Transaction Database

PaySim is a separate synthetic financial transaction dataset.

It is not part of the Olist relational schema.

It is used to demonstrate financial transaction analysis and unusual transaction patterns.

Important fields include:

Column	Description
step	Simulation time step
type	Transaction type
amount	Transaction amount
nameOrig	Originating account
oldbalanceOrg	Original account balance
newbalanceOrig	Updated account balance
nameDest	Destination account
oldbalanceDest	Original destination balance
newbalanceDest	Updated destination balance
isFraud	Fraud indicator
isFlaggedFraud	Flagged transaction indicator

PaySim can support investigations such as:

* Unusual transaction amounts.
* Transaction type distributions.
* Fraud-labelled transaction analysis.
* Balance inconsistencies.
* Transaction volume anomalies.

The PaySim dataset is maintained separately to avoid creating false relationships with Olist customers, orders, or payments.

8.3 Knowledge Base Tables

These tables store technical documentation and document embeddings.

documents

Column	Description
id	Primary key
title	Document title
doc_type	Document format/type
category	Document category
content	Original document content
is_processed	Processing status
created_at	Upload timestamp

document_chunks

Column	Description
id	Primary key
document_id	Reference to documents
content	Extracted text chunk
embedding	Vector embedding
token_count	Number of tokens
metadata	Source and chunk metadata

Relationship:

documents
    |
    | 1:N
    |
document_chunks

8.4 Application Monitoring Tables

agent_runs

Stores the execution information for each investigation.

Column	Description
id	Primary key
run_id	Unique investigation ID
user_query	Original query
status	Execution status
is_valid	Validation status
confidence_score	Report confidence
total_tokens	Total token consumption
estimated_cost_usd	Estimated API cost
created_at	Execution timestamp

monitoring_events

Stores individual execution events.

Column	Description
id	Primary key
run_id	Associated investigation
event_type	Event category
agent_name	Executing agent
input_tokens	Input token usage
output_tokens	Output token usage
latency_ms	Execution latency
model_used	Model identifier
error	Error details

tool_calls

Stores operational tool execution records.

Column	Description
id	Primary key
run_id	Associated investigation
tool_name	Tool identifier
tool_input	Input parameters
tool_output	Execution output
is_authorized	Authorization status
success	Execution status

evaluation_results

Stores AI evaluation results.

Column	Description
id	Primary key
question	Evaluation question
answer_relevance	Answer relevance score
faithfulness	Faithfulness score
retrieval_precision	Retrieval precision
retrieval_recall	Retrieval recall
overall_score	Combined evaluation score

⸻

9. Dataset Sources

The project uses multiple datasets for different purposes.

Dataset	Source	Location	Purpose
Olist E-Commerce	Public dataset	data/transactions/	Primary transactional database
Stripe Payment Errors	Stripe documentation	data/knowledge_base/	Technical knowledge base
PaySim	Synthetic financial dataset	data/seed/	Financial transaction analysis
RAGBench TechQA	RAGBench benchmark	data/evaluation/	RAG evaluation

Expected Files

data/
│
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
│
├── knowledge_base/
│   └── stripe_payment_error_codes.md
│
├── seed/
│   ├── PS_20174392719_1491204439457_log.csv
│   └── sample_transactions.json
│
└── evaluation/
    ├── ragbench_techqa.parquet
    └── evaluation_dataset.json

The original RAGBench Parquet file is converted into JSON for the evaluation pipeline.

PaySim records remain separate from the Olist transactional database.

Any manually generated incidents or service degradation scenarios are explicitly labelled as synthetic demonstration data.

⸻

10. RAG Architecture

The platform uses Retrieval-Augmented Generation to provide technical knowledge to the investigation agents.

Document Ingestion

graph TD
    A[Technical Documents]
    A --> B[Document Loader]
    B --> C[Text Cleaning]
    C --> D[Recursive Text Splitter]
    D --> E[Embedding Generation]
    E --> F[(PostgreSQL + pgvector)]

Retrieval Pipeline

graph TD
    A[User Query]
    A --> B[Query Embedding]
    B --> C[Vector Similarity Search]
    C --> D[Top-K Documents]
    D --> E[Similarity Filtering]
    E --> F[Context Construction]
    F --> G[LLM]
    G --> H[Grounded Answer]

Chunking Configuration

Parameter	Value
Chunk Size	1000 characters
Chunk Overlap	200 characters
Retrieval	Top-K similarity search
Similarity Metric	Cosine similarity
Context Budget	3000 tokens

Context Engineering

The RAG pipeline implements:

* Source-aware document chunks.
* Document metadata preservation.
* Context size restrictions.
* Similarity threshold filtering.
* Source attribution.
* Evidence-based response generation.

The embedding model and vector dimensions must remain consistent between document ingestion and query retrieval.

⸻

11. SQL Intelligence Pipeline

The SQL Agent provides natural-language access to structured business information.

Workflow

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

Example Questions

* How many orders were placed?
* Which product categories generate the highest revenue?
* What are the most common payment types?
* Which states have the highest order volumes?
* What is the average order value?
* Which orders have delayed deliveries?
* What percentage of orders were cancelled?

SQL Safety

The SQL execution layer implements:

* SELECT-only query restrictions.
* Query validation.
* Table allowlisting.
* Parameterized execution where applicable.
* Query timeouts.
* Restricted database permissions.

The SQL Agent cannot modify transactional records.

⸻

12. Incident Investigation Workflow

The investigation workflow combines evidence from multiple sources.

Example

User:

“Analyze payment activity and identify unusual transaction patterns.”

Execution:

Step 1: Supervisor

Classifies the request and prepares the investigation plan.

Step 2: SQL Agent

Analyzes Olist payment records.

Step 3: RAG Agent

Retrieves relevant Stripe payment error documentation.

Step 4: Tool Agent

Checks approved operational statistics and available dataset information.

Step 5: Investigation Agent

Combines the available evidence.

Step 6: Validation Agent

Checks the report against the retrieved evidence.

Step 7: Final Response

Produces an investigation report containing:

{
    "investigation_summary": "...",
    "observations": [],
    "evidence": [],
    "potential_causes": [],
    "recommendations": [],
    "confidence_score": 0.0,
    "validation_status": "..."
}

The example illustrates the output structure, not a guaranteed finding.

The system must not infer that a Stripe error documented in the knowledge base occurred in an Olist transaction unless the underlying transaction data actually contains supporting evidence.

⸻

13. API Documentation

Method	Endpoint	Description
GET	/health	Platform health check
POST	/api/investigate	Start investigation
GET	/api/investigate/runs	List investigations
GET	/api/investigate/runs/{run_id}	Retrieve investigation details
POST	/api/knowledge/upload	Upload knowledge documents
POST	/api/knowledge/search	Semantic document search
GET	/api/knowledge/documents	List documents
POST	/api/sql/analyze	Natural-language SQL analysis
GET	/api/monitoring/events	Retrieve monitoring events
GET	/api/monitoring/stats	Monitoring statistics
GET	/api/cost/summary	Token and cost summary
POST	/api/evaluation/run	Execute evaluation
GET	/api/evaluation/results	Evaluation history

Interactive API documentation:

http://localhost:8000/docs

⸻

14. Project Structure

EnterpriseOps-AI/
│
├── backend/
│   ├── agents/
│   │   ├── supervisor.py
│   │   ├── sql_agent.py
│   │   ├── rag_agent.py
│   │   ├── tool_agent.py
│   │   ├── investigation_agent.py
│   │   └── validation_agent.py
│   │
│   ├── graph/
│   │   ├── workflow.py
│   │   └── state.py
│   │
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── seed.py
│   │
│   ├── rag/
│   │   ├── ingestion.py
│   │   ├── embeddings.py
│   │   ├── retrieval.py
│   │   └── chunking.py
│   │
│   ├── sql/
│   │   ├── generator.py
│   │   ├── validator.py
│   │   └── executor.py
│   │
│   ├── guardrails/
│   │   └── engine.py
│   │
│   ├── evaluation/
│   │   ├── evaluator.py
│   │   └── metrics.py
│   │
│   ├── monitoring/
│   │   ├── logger.py
│   │   └── cost_tracker.py
│   │
│   ├── api/
│   │   ├── investigation.py
│   │   ├── knowledge.py
│   │   ├── sql.py
│   │   ├── monitoring.py
│   │   └── evaluation.py
│   │
│   └── main.py
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── App.jsx
│   │
│   └── package.json
│
├── data/
│   ├── transactions/
│   ├── knowledge_base/
│   ├── seed/
│   └── evaluation/
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md

⸻

15. Technology Stack

Layer	Technology
Frontend	React.js, Vite
Backend	Python, FastAPI
AI Orchestration	LangGraph
LLM Framework	LangChain
LLM Provider	NVIDIA API / compatible provider
Embeddings	Configurable embedding model
Vector Database	PostgreSQL + pgvector
Relational Database	PostgreSQL
ORM	SQLAlchemy
Data Processing	Pandas, NumPy
Evaluation	LLM-as-judge, custom metrics
Validation	Pydantic
Containers	Docker, Docker Compose
CI/CD	GitHub Actions
Cloud	AWS
Testing	pytest, httpx

⸻

16. Environment Variables

Create a .env file in the project root.

Example:

# LLM Provider
LLM_PROVIDER=nvidia
NVIDIA_API_KEY=your_nvidia_api_key
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
LLM_MODEL=your_supported_nvidia_model
# Embeddings
EMBEDDING_PROVIDER=your_embedding_provider
EMBEDDING_MODEL=your_embedding_model
EMBEDDING_DIMENSION=your_embedding_dimension
# Database
DATABASE_URL=postgresql+asyncpg://postgres:password@localhost:5432/enterpriseops
# Application
DEBUG=False
LOG_LEVEL=INFO
CORS_ORIGINS=http://localhost:3000
# RAG
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
TOP_K=5
SIMILARITY_THRESHOLD=0.70
MAX_CONTEXT_TOKENS=3000
# SQL
SQL_QUERY_TIMEOUT=30
SQL_MAX_ROWS=1000

The embedding provider is configured separately from the LLM provider. The selected embedding model must support the configured vector dimension.

Never commit .env or API keys to GitHub.

⸻

17. Installation and Setup

Prerequisites

* Python 3.11+
* Node.js 20+
* PostgreSQL 16
* pgvector extension
* Git
* NVIDIA API key or another supported LLM provider

Step 1: Clone Repository

git clone https://github.com/your-username/enterpriseops-ai.git
cd enterpriseops-ai

Step 2: Create Virtual Environment

python -m venv venv

Activate:

macOS/Linux:

source venv/bin/activate

Windows:

venv\Scripts\activate

Step 3: Install Dependencies

pip install -r requirements.txt

Step 4: Install Frontend Dependencies

cd frontend
npm install
cd ..

Step 5: Configure Environment

cp .env.example .env

Add the required database credentials and API configuration.

⸻

18. Database Setup

Create the PostgreSQL database:

CREATE DATABASE enterpriseops;

Connect to the database:

CREATE EXTENSION IF NOT EXISTS vector;

The backend database initialization process creates the required application tables.

The Olist ingestion process loads the transactional CSV files into their corresponding PostgreSQL tables.

The PaySim ingestion process loads the selected synthetic transaction sample separately.

Database Separation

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

The Olist and PaySim datasets must not be joined using invented customer or transaction relationships.

⸻

19. Data Ingestion

The data ingestion pipeline imports datasets into PostgreSQL and prepares documents for retrieval.

Olist Ingestion

python -m backend.database.seed

The ingestion process should:

1. Read Olist CSV files.
2. Validate required columns.
3. Handle missing values.
4. Convert date columns.
5. Preserve source identifiers.
6. Load records into PostgreSQL.
7. Validate record counts and relationships.

PaySim Ingestion

python scripts/ingest_paysim.py

The PaySim ingestion process loads the selected transaction sample into its separate dataset table or analytical storage.

Knowledge Base Ingestion

python scripts/ingest_documents.py

The document pipeline:

1. Reads technical documentation.
2. Extracts text.
3. Splits documents into chunks.
4. Generates embeddings.
5. Stores chunks and embeddings in pgvector.

Evaluation Dataset Preparation

python scripts/prepare_evaluation.py

The preparation process converts the selected RAGBench TechQA Parquet records into the evaluation JSON format.

⸻

20. Running Locally

Backend

source venv/bin/activate
uvicorn backend.main:app --reload --port 8000

Frontend

Open another terminal:

cd frontend
npm run dev

Access Application

Frontend:

http://localhost:3000

Backend:

http://localhost:8000

API Documentation:

http://localhost:8000/docs

⸻

21. Docker Deployment

Build and start the application:

docker compose up --build

Stop:

docker compose down

Remove containers and volumes:

docker compose down -v

Docker Services

Service	Responsibility
PostgreSQL	Transactional and application database
Backend	FastAPI and LangGraph
Frontend	React application served through Nginx

The PostgreSQL container uses a pgvector-enabled image.

⸻

22. Evaluation Framework

The platform evaluates retrieval quality and generated response quality.

It uses a combination of deterministic metrics and LLM-as-judge evaluation.

Evaluation Metrics

Metric	Evaluation Method	Purpose
Retrieval Precision	Similarity threshold	Measures relevant retrieved chunks
Retrieval Recall	Expected evidence coverage	Measures retrieval completeness
Answer Relevance	LLM judge	Measures question-answer relevance
Faithfulness	LLM judge	Measures grounding in retrieved context
Context Utilization	LLM judge	Measures context usage
Structured Output Validity	Pydantic	Validates output structure

Running Evaluation

curl -X POST http://localhost:8000/api/evaluation/run \
-H "Content-Type: application/json" \
-d '{}'

The evaluation dataset is based on the prepared RAGBench TechQA records.

The evaluation results are stored in PostgreSQL.

A larger, manually reviewed evaluation set is required for reliable production-level quality assessment.

⸻

23. Guardrails and Security

The Guardrail Engine protects AI operations against unsafe inputs and unsupported execution.

Guardrail	Implementation
Input Validation	Request schema validation
Prompt Injection	Pattern-based checks and instruction separation
Input Length	Maximum character limit
SQL Safety	SELECT-only execution
Table Authorization	Database table allowlisting
Sensitive Information	Detection and output redaction
Context Management	Token budget enforcement
Structured Output	Pydantic validation
Confidence Assessment	Low-confidence report flagging
Tool Authorization	Approved tool allowlist

Database Security

* Use a restricted database account for AI-generated SQL.
* Prevent INSERT, UPDATE, and DELETE operations.
* Apply query timeouts.
* Restrict access to approved tables.
* Avoid exposing database credentials to the LLM.

Guardrails reduce risk but do not guarantee complete protection against prompt injection or malicious inputs.

⸻

24. Monitoring and Observability

Every investigation generates an execution trace.

Execution Trace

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

Tracked Information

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

Dashboard

The React dashboard provides access to:

* Investigation history.
* Agent execution traces.
* Token consumption.
* Cost summaries.
* Retrieval performance.
* Evaluation results.

⸻

25. CI/CD Pipeline

GitHub Actions automates testing and deployment workflows.

Pipeline

graph TD
    A[Push to GitHub]
    A --> B[Backend Tests]
    B --> C[Frontend Build]
    C --> D[Docker Build]
    D --> E[Push Container Image]
    E --> F[Deploy ECS Services]

Pipeline Activities

1. Install backend dependencies.
2. Execute backend tests.
3. Build React frontend.
4. Build Docker images.
5. On pushes to `main`, push images to Amazon ECR.
6. Redeploy the existing backend and frontend services on Amazon ECS.

AWS deployment requires separately provisioned infrastructure and configured GitHub Actions secrets and variables.

⸻

26. AWS Deployment

The deployment uses:

Component	AWS Service
Backend	Amazon ECS on Fargate
Frontend	Amazon ECS on Fargate
Database	Amazon RDS for PostgreSQL or another reachable PostgreSQL service
Container Registry	Amazon ECR
CI/CD	GitHub Actions

Before enabling the workflow, provision:

* An ECS cluster and backend/frontend services, with task definitions that use the ECR repositories `enterpriseops-backend:latest` and `enterpriseops-frontend:latest`.
* Both ECR repositories, load balancing, and network/security-group access.
* ECS Service Connect or service discovery so the frontend resolves the backend as `backend:8000`.
* Database connectivity and application environment variables in the backend task definition. Keep credentials in AWS Secrets Manager or ECS secrets.
* An IAM role trusted by GitHub Actions OIDC with least-privilege ECR push and ECS update permissions.

Configure `AWS_ROLE_TO_ASSUME` as a GitHub Actions environment secret and `AWS_REGION`, `AWS_ECS_CLUSTER`, `AWS_ECS_BACKEND_SERVICE`, and `AWS_ECS_FRONTEND_SERVICE` as environment variables in the `production` environment. The workflow pushes both `latest` and commit-SHA images, then forces a new deployment; ECS task definitions must refer to the `latest` tags.

The presence of the workflow does not establish that a live AWS deployment has been completed or verified.

⸻

27. Limitations

1. Dataset limitations: Olist contains historical e-commerce records, not live enterprise payment monitoring data.
2. PaySim limitations: PaySim is synthetic financial transaction data and is maintained separately from Olist.
3. Knowledge base limitations: Stripe documentation provides technical reference material but does not establish that a particular Stripe error occurred in the transactional dataset.
4. Sequential execution: The current LangGraph workflow executes evidence-gathering agents sequentially.
5. LLM dependency: AI investigation and generation require a configured LLM provider and sufficient API quota.
6. Evaluation dataset: A small evaluation dataset cannot establish production-level reliability.
7. Authentication: Production deployment requires user authentication and authorization.
8. External integrations: Live payment gateways, monitoring platforms, and incident management systems require separate integration adapters.
9. Synthetic incidents: Any generated enterprise incidents must remain explicitly labelled as synthetic.

⸻

28. Future Improvements

1. Parallel Agent Execution: Use LangGraph fan-out execution to run SQL, RAG, and tool gathering concurrently.
2. Human-in-the-Loop: Introduce approval workflows for critical investigation recommendations.
3. Authentication: Implement role-based access control.
4. Real-Time Monitoring: Integrate external operational monitoring systems.
5. Streaming Responses: Display agent execution progress using WebSockets or Server-Sent Events.
6. Advanced Retrieval: Implement hybrid search combining semantic and lexical retrieval.
7. Reranking: Introduce cross-encoder reranking for improved retrieval relevance.
8. Advanced Evaluation: Expand evaluation datasets and introduce regression testing.
9. Alerting: Integrate incident notification services.
10. Multi-Tenancy: Support isolated knowledge bases and access permissions for different enterprise teams.

⸻

Project Summary

EnterpriseOps AI demonstrates how multi-agent orchestration, Retrieval-Augmented Generation, natural-language SQL, and evidence validation can be combined to build an AI-powered enterprise investigation platform.

The system integrates structured e-commerce transaction data, synthetic financial transaction data, and technical documentation into a unified investigation workflow.

By combining LangGraph, LangChain, PostgreSQL, pgvector, FastAPI, and React, the platform provides a foundation for automated business analysis and evidence-grounded operational investigations.

Core Technologies

Python · FastAPI · React.js · LangChain · LangGraph · Multi-Agent Systems · RAG · PostgreSQL · pgvector · NVIDIA API · Embeddings · SQL Intelligence · Prompt Engineering · Structured Outputs · AI Evaluation · Guardrails · Monitoring · Docker · GitHub Actions · AWS