# ingestion

Everything that gets a Knowledge Base's own content into the system. SQLAlchemy 2.0
async ORM (see `docs/spec/decisions/repository-and-operation.md`): `models.py` holds the
declarative models; `knowledge_bases.py` and `papers.py`'s repository functions each take
an already-open `AsyncSession`, left to the caller (the `api` layer) to obtain from the
session factory and commit/close.

`papers.py`'s `ingest_pdf` orchestrates one Paper upload end to end: `pdf.py` extracts
text (`extract_lines`) and raw PDF metadata (`extract_pdf_metadata`);
`copyright_guardrail.py`'s `check_copyright` is a deterministic, model-free heuristic
(ADR 0003) flagging a likely paywalled/closed source; `metadata.py`'s `extract_metadata`
is a best-effort Worker-role model call (ADR 0002) for title/authors/year/venue (user
story 4) that degrades to an empty result on any failure or missing API key, never
failing ingestion. Both results are recorded on the Paper before chunking/embedding runs
(`marginalia.rag`), so a later parse/embedding failure never loses them. `metadata.py`
calls the `groq` SDK directly rather than through a model factory — see the module's
docstring and the PR that added it for why building the full three-role factory now
would be scope creep (Phase 2 instead).
