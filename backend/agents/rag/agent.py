"""
backend/agents/rag/ — Knowledge / RAG Agent for NexusAI.
"""

from typing import Any, Dict, List
from backend.rag.pipeline import get_rag_pipeline


class RAGAgent:
    """
    Knowledge / RAG Agent:
      - Retrieves relevant enterprise context via pgvector (1536-d).
      - Returns cited, evidence-backed knowledge chunks.
    """

    def __init__(self, llm=None):
        self.llm = llm
        self.pipeline = get_rag_pipeline()

    async def retrieve(self, db, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        return await self.pipeline.retrieve(db=db, query=query, top_k=top_k)
