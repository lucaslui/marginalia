# ingestion

Everything that gets a Knowledge Base's own content into the system: Knowledge Base
persistence today (`models.py`, `knowledge_bases.py`), and — landing in the next tasks of
`docs/ROADMAP.md` Phase 1 — PDF upload, parsing, chunking, embedding/upsert into Qdrant,
Paper metadata extraction and the Copyright Guardrail signal. SQLAlchemy 2.0 async ORM
(see `docs/spec/decisions/repository-and-operation.md`): `models.py` holds the
declarative models, `knowledge_bases.py`'s repository functions take an already-open
`AsyncSession`, left to the caller (the `api` layer) to obtain from the session factory
and commit/close.
