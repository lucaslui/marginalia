# Architecture Decision Records

Same compact format throughout: context, decision and consequence in one dense
paragraph, no template boilerplate (see root `CLAUDE.md`). Each file's frontmatter
carries a `status` and a `date`:

- **`Proposed`** — drafted (by an agent or Lucas), not yet confirmed. The `date` is when
  it was drafted. Architecture decisions are Lucas's call as tech lead (see root
  `CLAUDE.md`'s "Roles") — a Proposed ADR isn't acted on as settled until he accepts it.
- **`Accepted`** — confirmed, current. Update the `date` to the acceptance date when a
  Proposed ADR is accepted.
- **`Superseded by NNNN`** — replaced by a later decision. Add a one-line note to the
  superseded file pointing at the one that replaces it.

| # | Decision | Status | Date |
|---|---|---|---|
| [0001](0001-cheap-llm-instead-of-paid-decision-service.md) | Cheap LLM with structured output instead of a paid decision service | Accepted | 2026-12-29 |
| [0002](0002-three-model-roles-openai-and-groq.md) | Three model roles: generator, worker and judge, on OpenAI and Groq | Accepted | 2026-12-29 |
| [0003](0003-pdf-ingestion-and-copyright-check.md) | PDF ingestion with an explicit copyright confirmation, not a silent assumption | Accepted | 2026-12-29 |
| [0004](0004-human-in-the-loop-without-an-operator-role.md) | Human-in-the-loop without a separate operator role | Accepted | 2026-12-29 |
| [0005](0005-sqlalchemy-and-alembic-for-persistence-and-migrations.md) | SQLAlchemy 2.0 (async) + Alembic for persistence and migrations | Accepted | 2026-12-29 |
| [0006](0006-local-fastembed-and-pdfplumber-for-ingestion.md) | Local fastembed (dense + sparse) and pdfplumber for PDF ingestion | Accepted | 2026-12-29 |
| [0007](0007-tailwind-and-hand-rolled-ui-components.md) | Tailwind CSS v4 and a hand-rolled `components/ui/` folder, not a component-library dependency | Accepted | 2026-12-30 |
| [0008](0008-anthropic-replaces-openai-for-the-generator-role.md) | Anthropic replaces OpenAI for the generator role | Accepted | 2027-01-01 |
| [0009](0009-langgraph-for-the-question-path-and-a-swappable-model-client-port.md) | LangGraph for the question-path graph, and a swappable `ModelClient` port | Accepted | 2027-01-01 |
| [0010](0010-postgres-backed-queue-and-listen-notify-sse.md) | Postgres-backed queue over Redis/Celery, and LISTEN/NOTIFY for SSE | Proposed | 2027-01-02 |
