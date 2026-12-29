# ingestion

Everything that gets a Knowledge Base's own content into the system: Knowledge Base
persistence today (`knowledge_bases.py`), and — landing in the next tasks of
`docs/ROADMAP.md` Phase 1 — PDF upload, parsing, chunking, embedding/upsert into Qdrant,
Paper metadata extraction and the Copyright Guardrail signal. Plain psycopg, no ORM (see
`docs/spec/decisions/repository-and-operation.md`); functions take an already-open
connection, left to the caller (the `api` layer) to obtain from the pool.
