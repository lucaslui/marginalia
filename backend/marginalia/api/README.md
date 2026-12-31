# api

Minimal REST surface in FastAPI, no domain logic. `GET /health` reports whether Postgres
and Qdrant actually respond (not just whether the process is up) — the Phase 0 proof
that backend, infra and frontend are wired together. `knowledge_bases.py` is CRUD for
Knowledge Bases, delegating to `marginalia.ingestion`. `papers.py` is upload (with the
copyright confirmation checkbox), listing, deletion (Paper row plus its Qdrant points —
see `marginalia.rag.index.delete_paper_chunks`) and copyright re-confirmation, all
delegating to `marginalia.ingestion.papers`. CORS origins come from `ORIGINS_ALLOWED`.
Each router gets a SQLAlchemy async session factory handed to it by `create_app` (see
`marginalia.core.db`); routes for later phases land here the same way, each as its own
router module included from `create_app`.
