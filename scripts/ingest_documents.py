"""
scripts/ingest_documents.py — Ingest knowledge base documents into the RAG pipeline.

Reads markdown documents from data/knowledge_base/ and ingests them into
PostgreSQL + pgvector via the RAGPipeline.

Each document is split into chunks, embedded, and stored with source metadata
for citation and attribution.

Usage:
    python scripts/ingest_documents.py
"""

import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database.connection import AsyncSessionLocal
from backend.rag.pipeline import get_rag_pipeline

KNOWLEDGE_BASE_DIR = Path("data/knowledge_base")


async def main() -> None:
    pipeline = get_rag_pipeline()

    md_files = sorted(KNOWLEDGE_BASE_DIR.glob("*.md"))
    if not md_files:
        print(f"No markdown files found in {KNOWLEDGE_BASE_DIR}")
        return

    async with AsyncSessionLocal() as db:
        from sqlalchemy import select
        from backend.database.models import Document, DocumentChunk

        for md_file in md_files:
            content = md_file.read_text(encoding="utf-8").strip()
            title = md_file.stem.replace("_", " ").title()
            existing = await db.execute(
                select(Document).where(Document.filename == md_file.name)
            )
            if existing.scalar_one_or_none():
                print(f"  ✓ Already ingested: {title} ({md_file.name})")
                continue

            doc_type = "GUIDE"
            category = "GENERAL"
            doc_metadata = {
                "source": md_file.name,
                "is_internal": "stripe" not in md_file.name.lower(),
            }

            try:
                await pipeline.ingest_document(
                    db=db,
                    title=title,
                    filename=md_file.name,
                    content=content,
                    doc_type=doc_type,
                    category=category,
                    uploaded_by="system",
                    doc_metadata=doc_metadata,
                )
                print(f"  ✓ Ingested: {title} ({md_file.name})")
            except Exception as exc:
                print(f"  ✗ Failed to ingest {md_file.name}: {exc}")

        print("✓ Knowledge base ingestion complete.")


if __name__ == "__main__":
    asyncio.run(main())