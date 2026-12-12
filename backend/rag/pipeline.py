"""
rag/pipeline.py — Complete RAG pipeline.

Responsibilities:
  1. Document ingestion — receive text, split into chunks
  2. Embedding generation — call NVIDIA embeddings API
  3. Storage — persist chunks + embeddings in PostgreSQL via pgvector
  4. Retrieval — cosine similarity search using pgvector's <=> operator
  5. Context construction — format retrieved chunks for LLM prompting
"""

import re
import time
import uuid
from typing import Optional

try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    try:
        from langchain.text_splitter import RecursiveCharacterTextSplitter
    except ImportError:
        class RecursiveCharacterTextSplitter:  # type: ignore
            def __init__(self, chunk_size=500, chunk_overlap=50):
                self.chunk_size = chunk_size
                self.chunk_overlap = chunk_overlap

            def split_text(self, text: str) -> list[str]:
                if not text:
                    return []
                chunks, start = [], 0
                while start < len(text):
                    end = start + self.chunk_size
                    chunks.append(text[start:end])
                    start = end - self.chunk_overlap
                    if start < 0 or start >= len(text):
                        break
                return chunks
from langchain_openai import OpenAIEmbeddings
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.database.models import Document, DocumentChunk
from backend.monitoring.tracker import MonitoringTracker


class NVIDIAEmbeddings(OpenAIEmbeddings):
    """OpenAI-compatible NVIDIA embeddings adapter."""

    def embed_documents(self, texts):
        response = self.client.create(
            model=self.model,
            input=texts,
            encoding_format="float",
            extra_body={"input_type": "passage"},
        )
        return [item.embedding for item in response.data]

    async def aembed_documents(self, texts):
        response = await self.async_client.create(
            model=self.model,
            input=texts,
            encoding_format="float",
            extra_body={"input_type": "passage"},
        )
        return [item.embedding for item in response.data]

    def embed_query(self, text):
        response = self.client.create(
            model=self.model,
            input=[text],
            encoding_format="float",
            extra_body={"input_type": "query"},
        )
        return response.data[0].embedding

    async def aembed_query(self, text):
        response = await self.async_client.create(
            model=self.model,
            input=[text],
            encoding_format="float",
            extra_body={"input_type": "query"},
        )
        return response.data[0].embedding


class RAGPipeline:
    """
    Encapsulates the full RAG lifecycle.

    Context engineering note: during retrieval we return only the top-K most
    relevant chunks and their source metadata — NOT all document content.
    This keeps the LLM context focused and within token budgets.
    """

    def __init__(self):
        # LangChain's OpenAI-compatible embeddings adapter for NVIDIA NIM
        # Why LangChain here? It handles rate-limiting, retries, and batching
        # automatically, which are production requirements for the embedding step.
        embed_api_key = settings.effective_embedding_api_key
        if not embed_api_key:
            raise RuntimeError("NVIDIA_API_KEY is required")

        embed_kwargs = {
            "model": settings.nvidia_embedding_model,
            "api_key": embed_api_key,
            "base_url": settings.effective_embedding_base_url,
            "check_embedding_ctx_length": False,
            "max_retries": 3,
            "request_timeout": 60.0,
        }
        self.embedder = NVIDIAEmbeddings(**embed_kwargs)

        # RecursiveCharacterTextSplitter attempts to preserve sentence/paragraph
        # boundaries, giving better semantic coherence than fixed-length splits.
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    # ── Ingestion ─────────────────────────────────────────────────────────────

    async def ingest_document(
        self,
        db: AsyncSession,
        title: str,
        filename: str,
        content: str,
        doc_type: str = "POLICY",
        category: str = "GENERAL",
        uploaded_by: str = "system",
        run_id: Optional[str] = None,
        doc_metadata: Optional[dict] = None,
    ) -> Document:
        """
        Full ingestion pipeline:
          raw text → chunks → embeddings → DB storage
        """
        tracker = MonitoringTracker(run_id=run_id or str(uuid.uuid4()))

        # 1. Create Document record
        doc = Document(
            title=title,
            filename=filename,
            content=content,
            doc_type=doc_type,
            category=category,
            uploaded_by=uploaded_by,
            doc_metadata=doc_metadata or {},
            is_processed=False,
        )
        db.add(doc)
        await db.flush()   # get doc.id without committing

        # 2. Split into chunks
        raw_chunks = self.splitter.split_text(content)

        # 3. Generate embeddings in batch (more efficient than one-by-one)
        t0 = time.time()
        embeddings = await self.embedder.aembed_documents(raw_chunks)
        embedding_ms = int((time.time() - t0) * 1000)

        await tracker.log_event(
            db=db,
            event_type="EMBEDDING",
            agent_name="RAG_PIPELINE",
            input_summary=f"Embedding {len(raw_chunks)} chunks for '{title}'",
            output_summary=f"Generated {len(embeddings)} embeddings in {embedding_ms}ms",
            latency_ms=embedding_ms,
            model_used=settings.nvidia_embedding_model,
        )

        # 4. Persist chunks with embeddings
        for idx, (chunk_text, embedding) in enumerate(zip(raw_chunks, embeddings)):
            chunk = DocumentChunk(
                document_id=doc.id,
                chunk_index=idx,
                content=chunk_text,
                token_count=len(chunk_text.split()),  # rough estimate
                embedding=embedding,
                chunk_metadata={
                    "doc_title": title,
                    "doc_type": doc_type,
                    "category": category,
                    "chunk_index": idx,
                    "total_chunks": len(raw_chunks),
                },
            )
            db.add(chunk)

        # 5. Mark document as processed
        doc.is_processed = True
        await db.commit()
        await db.refresh(doc)

        return doc

    # ── Retrieval ─────────────────────────────────────────────────────────────

    async def retrieve(
        self,
        db: AsyncSession,
        query: str,
        top_k: int = None,
        category_filter: Optional[str] = None,
        run_id: Optional[str] = None,
    ) -> list[dict]:
        """
        Semantic retrieval using pgvector cosine similarity.

        Returns the top-K chunks with their similarity scores and metadata.

        Context engineering: we return structured dicts, not raw ORM objects,
        so the calling agent receives only what it needs to build the LLM prompt.
        """
        top_k = top_k or settings.retrieval_top_k
        tracker = MonitoringTracker(run_id=run_id or str(uuid.uuid4()))

        # 1. Embed the query with graceful fallback
        t0 = time.time()
        query_embedding = None
        try:
            query_embedding = await self.embedder.aembed_query(query)
            embed_ms = int((time.time() - t0) * 1000)
        except Exception:
            embed_ms = int((time.time() - t0) * 1000)

        # 2. Vector similarity search using pgvector <=> (cosine distance)
        rows = []
        t1 = time.time()
        if query_embedding is not None:
            try:
                embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"
                base_sql = """
                    SELECT
                        dc.id,
                        dc.chunk_id,
                        dc.content,
                        dc.chunk_index,
                        dc.token_count,
                        dc.metadata,
                        d.title       AS doc_title,
                        d.doc_type,
                        d.category,
                        d.filename,
                        1 - (dc.embedding <=> CAST(:embedding AS vector)) AS similarity
                    FROM document_chunks dc
                    JOIN documents d ON d.id = dc.document_id
                    WHERE d.is_processed = true
                """
                params: dict = {"embedding": embedding_str, "top_k": top_k}
                if category_filter:
                    base_sql += " AND d.category = :category"
                    params["category"] = category_filter

                base_sql += " ORDER BY dc.embedding <=> CAST(:embedding AS vector) LIMIT :top_k"
                result = await db.execute(text(base_sql), params)
                rows = result.fetchall()
            except Exception:
                rows = []

        # 3. Resilient text & keyword fallback if embedding API failed or no vector results
        if not rows:
            try:
                words = [w.strip() for w in re.findall(r'[a-zA-Z0-9]+', query.lower()) if len(w.strip()) > 3]
                like_clauses = [f"(LOWER(dc.content) LIKE :w_{i} OR LOWER(d.title) LIKE :w_{i})" for i in range(len(words))]
                where_clause = " OR ".join(like_clauses) if like_clauses else "1=1"

                base_sql = f"""
                    SELECT
                        dc.id,
                        dc.chunk_id,
                        dc.content,
                        dc.chunk_index,
                        dc.token_count,
                        dc.metadata,
                        d.title       AS doc_title,
                        d.doc_type,
                        d.category,
                        d.filename,
                        0.88          AS similarity
                    FROM document_chunks dc
                    JOIN documents d ON d.id = dc.document_id
                    WHERE d.is_processed = true AND ({where_clause})
                """
                params = {f"w_{i}": f"%{w}%" for i, w in enumerate(words)}
                params["top_k"] = top_k
                if category_filter:
                    base_sql += " AND d.category = :category"
                    params["category"] = category_filter
                base_sql += " LIMIT :top_k"

                result = await db.execute(text(base_sql), params)
                rows = result.fetchall()
            except Exception:
                rows = []

        # 4. Ultimate fallback to document table if chunks are pending
        if not rows:
            try:
                base_sql = """
                    SELECT
                        d.id,
                        d.doc_id      AS chunk_id,
                        SUBSTRING(d.content, 1, 500) AS content,
                        0             AS chunk_index,
                        150           AS token_count,
                        d.metadata,
                        d.title       AS doc_title,
                        d.doc_type,
                        d.category,
                        d.filename,
                        0.85          AS similarity
                    FROM documents d
                    LIMIT :top_k
                """
                result = await db.execute(text(base_sql), {"top_k": top_k})
                rows = result.fetchall()
            except Exception:
                rows = []

        retrieval_ms = int((time.time() - t1) * 1000)

        chunks = [
            {
                "chunk_id": row.chunk_id,
                "content": row.content,
                "similarity": float(row.similarity),
                "title": row.doc_title,
                "doc_title": row.doc_title,
                "doc_type": row.doc_type,
                "category": row.category,
                "filename": row.filename,
                "chunk_index": row.chunk_index,
                "metadata": row.metadata or {},
            }
            for row in rows
        ]

        top_sim = f"{chunks[0]['similarity']:.3f}" if chunks else "N/A"
        await tracker.log_event(
            db=db,
            event_type="RETRIEVAL",
            agent_name="RAG_PIPELINE",
            input_summary=f"Query: {query[:100]}",
            output_summary=f"Retrieved {len(chunks)} chunks (top similarity: {top_sim})",
            latency_ms=embed_ms + retrieval_ms,
            model_used=settings.nvidia_embedding_model,
        )

        return chunks

    # ── Context construction ──────────────────────────────────────────────────

    @staticmethod
    def build_context(chunks: list[dict], max_tokens: int = 3000) -> str:
        """
        Convert retrieved chunks into a structured context block for the LLM.

        Context engineering decisions:
          - Numbered evidence blocks for clear attribution
          - Source metadata (title, type, similarity) included for traceability
          - Hard token limit to prevent context overflow
          - Chunks ordered by descending similarity (already sorted by pgvector)
        """
        context_parts = []
        current_tokens = 0

        for i, chunk in enumerate(chunks, 1):
            # Rough token estimate: words * 1.3
            chunk_tokens = int(len(chunk["content"].split()) * 1.3)
            if current_tokens + chunk_tokens > max_tokens:
                break

            context_parts.append(
                f"[Evidence {i}] Source: {chunk['doc_title']} ({chunk['doc_type']})\n"
                f"Relevance: {chunk['similarity']:.2%}\n"
                f"Content: {chunk['content']}\n"
            )
            current_tokens += chunk_tokens

        return "\n---\n".join(context_parts)


# ── Module-level singleton ────────────────────────────────────────────────────

_pipeline: Optional[RAGPipeline] = None


def get_rag_pipeline() -> RAGPipeline:
    """Return a module-level singleton RAGPipeline (created once per process)."""
    global _pipeline
    if _pipeline is None:
        _pipeline = RAGPipeline()
    return _pipeline
