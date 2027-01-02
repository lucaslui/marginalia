"""Seam-1 fakes (`docs/spec/testing.md`, `backend-testing` skill) shared across
`tests/graph/`: a fake Decision Engine that returns a scripted verdict per Pydantic
schema class, a fake generator-role `ModelClient`, and a fake `Retriever` — no real
model, Postgres or Qdrant anywhere in this seam.
"""

from __future__ import annotations

from typing import TypeVar
from uuid import UUID

from pydantic import BaseModel

from marginalia.rag.search import RetrievedChunk

T = TypeVar("T", bound=BaseModel)


class FakeDecisionEngine:
    """Scripted per Pydantic schema class, so a test drives one exact branch of the
    graph deterministically instead of depending on what a real model would decide."""

    def __init__(self, **responses: BaseModel) -> None:
        self._responses = responses

    def decide(self, *, system: str, user: str, schema: type[T]) -> T:
        response = self._responses.get(schema.__name__)
        if response is None:
            raise AssertionError(f"no scripted response configured for {schema.__name__}")
        return response  # type: ignore[return-value]


class FakeGenerator:
    """A fake generator-role `ModelClient`. Only `generate_text` is ever called on the
    generator role in this graph — structured output goes through the Decision Engine
    (`FakeDecisionEngine` above), never straight to the generator client — so
    `generate_structured` asserts it's unreachable."""

    def __init__(self, text: str = "A fake grounded answer [1].") -> None:
        self._text = text

    def generate_text(self, *, system: str, user: str, effort: str = "medium") -> str:
        return self._text

    def generate_structured(
        self, *, system: str, user: str, schema: type[T], effort: str = "medium"
    ) -> T:
        raise AssertionError("the generator role is only asked for free text in this graph")


def fake_retriever(chunks: list[RetrievedChunk]):
    def retrieve(query: str, *, knowledge_base_id: UUID, limit: int = 8) -> list[RetrievedChunk]:
        return chunks

    return retrieve
