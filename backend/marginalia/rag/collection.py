"""Qdrant collection naming: one collection per Knowledge Base, so retrieval (Phase 2)
never mixes Papers across Knowledge Bases (`docs/spec/decisions/rag.md`).
"""

from __future__ import annotations

from uuid import UUID


def collection_name(knowledge_base_id: UUID) -> str:
    return f"kb_{knowledge_base_id}"
