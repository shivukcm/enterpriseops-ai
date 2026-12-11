"""
database/connection.py — Async SQLAlchemy engine + session factory.

We use asyncpg as the async PostgreSQL driver because FastAPI is async-first
and asyncpg outperforms psycopg2 in high-concurrency scenarios.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from backend.config import settings

logger = logging.getLogger(__name__)


# ── SQLAlchemy base ───────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    """All ORM models inherit from this base."""
    pass


# ── Engine ────────────────────────────────────────────────────────────────────

def create_engine() -> AsyncEngine:
    return create_async_engine(
        settings.database_url,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        echo=settings.debug,
        pool_pre_ping=True,           # detect stale connections
    )


engine: AsyncEngine = create_engine()

# Session factory — use this everywhere instead of calling AsyncSession directly
AsyncSessionLocal: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ── Dependency ────────────────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that yields a database session.

    Usage:
        @router.get("/example")
        async def example(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_db_context() -> AsyncGenerator[AsyncSession, None]:
    """Context manager version for use outside FastAPI dependency injection."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """
    Create all tables, enable pgvector extension, and automatically
    migrate vector dimensions when switching embedding models/providers.

    Called once during application startup (lifespan).
    """
    async with engine.begin() as conn:
        # Enable pgvector extension (must exist on PostgreSQL server)
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))

        # Check existing embedding dimension if document_chunks table exists
        try:
            dim_res = await conn.execute(text("""
                SELECT atttypmod 
                FROM pg_attribute 
                WHERE attrelid = (SELECT oid FROM pg_class WHERE relname = 'document_chunks')
                  AND attname = 'embedding';
            """))
            current_dim_row = dim_res.fetchone()
            current_dim = current_dim_row[0] if current_dim_row else None

            if current_dim is not None and current_dim != settings.embedding_dimensions:
                logger.warning(
                    f"Vector embedding dimension mismatch detected! DB: {current_dim} vs Config: {settings.embedding_dimensions}. "
                    f"Auto-migrating document_chunks table for {settings.provider_name}..."
                )
                await conn.execute(text("TRUNCATE TABLE document_chunks;"))
                await conn.execute(text("UPDATE documents SET is_processed = false;"))
                await conn.execute(
                    text(f"ALTER TABLE document_chunks ALTER COLUMN embedding TYPE vector({settings.embedding_dimensions});")
                )
                logger.info("✓ document_chunks vector column successfully migrated to %s dimensions.", settings.embedding_dimensions)
        except Exception as e:
            logger.warning(f"Vector dimension check warning (non-fatal): {e}")

        # Create all tables defined via ORM models
        await conn.run_sync(Base.metadata.create_all)

        # Widen source-identifier columns to preserve full Olist IDs.
        await conn.execute(text(
            "ALTER TABLE customers ALTER COLUMN customer_code TYPE VARCHAR(64)"
        ))
        await conn.execute(text(
            "ALTER TABLE orders ALTER COLUMN order_number TYPE VARCHAR(64)"
        ))
        await conn.execute(text(
            "ALTER TABLE payments ALTER COLUMN payment_ref TYPE VARCHAR(100)"
        ))
