"""Stub for Phase 4 (`docs/GLOSSARY.md`'s Semantic/Episodic/Procedural Memory,
`docs/spec/decisions/graph.md`, `docs/ROADMAP.md`). `load_memory`/`save_memory` exist
with the shape Phase 4 will fill in — read/write nothing yet, so every Conversation
starts with empty memory and nothing is persisted at the end of one. This keeps the
graph's node sequence (`load_memory` → ... → `save_memory`) stable so Phase 4 only has
to implement these two functions, not re-wire the graph around them.

No `researcher_id` here: v1 is single-Researcher-per-deployment
(`docs/spec/out-of-scope.md`), so memory is scoped to a Knowledge Base alone.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from uuid import UUID


@dataclass(frozen=True)
class MemoryContext:
    """What `load_memory` recalls for a Knowledge Base at the start of a Conversation —
    always empty until Phase 4."""

    semantic_memory: list[str] = field(default_factory=list)
    episodic_memory: list[str] = field(default_factory=list)
    procedural_memory: str | None = None


def load_memory(*, knowledge_base_id: UUID) -> MemoryContext:
    return MemoryContext()


def save_memory(*, knowledge_base_id: UUID) -> None:
    return None
