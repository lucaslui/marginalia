"""FastAPI app factory. `create_app` takes its settings from outside, so the CLI wires it
to the real environment and tests can wire it to whatever they want.

`/health` reports whether Postgres and Qdrant actually respond, not just whether the
process is up — that's what proves the Phase 0 stack is wired together end to end.
"""

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from qdrant_client import QdrantClient

from marginalia.api.conversations import create_router as create_conversations_router
from marginalia.api.knowledge_bases import create_router as create_knowledge_bases_router
from marginalia.api.papers import create_router as create_papers_router
from marginalia.core.db import create_engine, create_session_factory
from marginalia.core.settings import Settings

HealthCheck = Callable[[], bool]


def create_app(settings: Settings) -> FastAPI:
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    qdrant_client = QdrantClient(url=settings.qdrant_url)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await engine.dispose()
        qdrant_client.close()

    app = FastAPI(title="Marginalia", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins_allowed,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    check_postgres = _postgres_responds(settings.database_url)
    check_qdrant = _qdrant_responds(settings.qdrant_url)

    @app.get("/health")
    def health() -> JSONResponse:
        postgres_ok, qdrant_ok = check_postgres(), check_qdrant()
        ok = postgres_ok and qdrant_ok
        return JSONResponse(
            {"status": "ok" if ok else "degraded", "postgres": postgres_ok, "qdrant": qdrant_ok},
            status_code=200 if ok else 503,
        )

    app.include_router(create_knowledge_bases_router(session_factory))
    app.include_router(create_papers_router(session_factory, qdrant_client))
    app.include_router(create_conversations_router(session_factory, settings.database_url))

    return app


def _postgres_responds(database_url: str) -> HealthCheck:
    def check() -> bool:
        try:
            with psycopg.connect(database_url, connect_timeout=3) as conn:
                conn.execute("SELECT 1")
            return True
        except psycopg.Error:
            return False

    return check


def _qdrant_responds(qdrant_url: str) -> HealthCheck:
    def check() -> bool:
        try:
            QdrantClient(url=qdrant_url, timeout=3).get_collections()
            return True
        except Exception:  # noqa: BLE001 - health check only reports whether it responded
            return False

    return check
