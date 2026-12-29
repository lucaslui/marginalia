"""Knowledge Base persistence (see `docs/GLOSSARY.md` and user stories 1/6). Plain
psycopg, no ORM (see `docs/spec/decisions/repository-and-operation.md`) — each function
takes an already-open connection; the API layer gets one from the pool and returns it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

import psycopg


@dataclass(frozen=True)
class KnowledgeBase:
    id: UUID
    name: str
    created_at: datetime


def create(conn: psycopg.Connection[dict[str, Any]], *, name: str) -> KnowledgeBase:
    row = conn.execute(
        "INSERT INTO knowledge_bases (name) VALUES (%s) RETURNING id, name, created_at",
        (name,),
    ).fetchone()
    assert row is not None
    return _from_row(row)


def list_all(conn: psycopg.Connection[dict[str, Any]]) -> list[KnowledgeBase]:
    rows = conn.execute(
        "SELECT id, name, created_at FROM knowledge_bases ORDER BY created_at DESC"
    ).fetchall()
    return [_from_row(row) for row in rows]


def get(conn: psycopg.Connection[dict[str, Any]], knowledge_base_id: UUID) -> KnowledgeBase | None:
    row = conn.execute(
        "SELECT id, name, created_at FROM knowledge_bases WHERE id = %s",
        (knowledge_base_id,),
    ).fetchone()
    return _from_row(row) if row is not None else None


def delete(conn: psycopg.Connection[dict[str, Any]], knowledge_base_id: UUID) -> bool:
    cursor = conn.execute("DELETE FROM knowledge_bases WHERE id = %s", (knowledge_base_id,))
    return cursor.rowcount > 0


def _from_row(row: dict[str, Any]) -> KnowledgeBase:
    return KnowledgeBase(id=row["id"], name=row["name"], created_at=row["created_at"])
