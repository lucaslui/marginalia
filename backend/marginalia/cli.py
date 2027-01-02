"""Operations commands (`marginalia`)."""

import asyncio
import os

import typer
import uvicorn
from langgraph.checkpoint.postgres import PostgresSaver
from qdrant_client import QdrantClient

from marginalia.api.app import create_app
from marginalia.core.db import create_engine, create_session_factory
from marginalia.core.models import GeneratorDecisionEngine, generator
from marginalia.core.settings import Settings, get_settings
from marginalia.graph.build import build_graph
from marginalia.queue import worker as worker_loop
from marginalia.queue.executor import RealGraphExecutor
from marginalia.rag.search import make_retriever

app = typer.Typer(help="Marginalia: operations commands.", no_args_is_help=True)


@app.callback()
def _callback() -> None:
    """Marginalia: operations commands."""
    # Typer collapses a single-command app into a default command (no subcommand name
    # needed); this callback keeps `marginalia api` requiring "api" as more commands land.


@app.command()
def api(host: str = "0.0.0.0", port: int = 8000) -> None:
    """Run the HTTP API (FastAPI)."""
    uvicorn.run(create_app(get_settings()), host=host, port=port)


@app.command()
def worker(poll_interval: float = 1.0) -> None:
    """Run the Postgres-backed queue worker: claims Jobs and invokes the question-path
    graph (`docs/spec/decisions/queueing-and-streaming.md`). Several instances of this
    command can run concurrently against the same queue — `queue.jobs.claim_next`'s
    `FOR UPDATE SKIP LOCKED` claim is what keeps them from double-processing a Job.
    """
    asyncio.run(_run_worker(get_settings(), poll_interval=poll_interval))


async def _run_worker(settings: Settings, *, poll_interval: float) -> None:
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    qdrant_client = QdrantClient(url=settings.qdrant_url)
    worker_id = f"worker-{os.getpid()}"

    # A durable, Postgres-backed checkpointer (not the in-memory one seam-1 tests use)
    # so a Job's graph execution state survives this process restarting — the same
    # durability Phase 3's Confirmation Gate will need for real interrupt/resume.
    with PostgresSaver.from_conn_string(settings.database_url) as checkpointer:
        checkpointer.setup()
        graph = build_graph(
            decision_engine=GeneratorDecisionEngine(generator()),
            generator=generator(),
            retriever=make_retriever(qdrant_client),
            checkpointer=checkpointer,
        )
        executor = RealGraphExecutor(graph)
        try:
            await worker_loop.run_forever(
                session_factory, executor=executor, worker_id=worker_id, poll_interval=poll_interval
            )
        finally:
            await engine.dispose()
            qdrant_client.close()


if __name__ == "__main__":
    app()
