# Roadmap

This is a multi-week build, not a single sprint. Phases are ordered so that each one
produces something runnable end-to-end before the next one adds depth — the same
principle the reference architecture follows: ship the thinnest full vertical slice
first, then thicken it.

- [x] **Phase 0 — Scaffolding (this week)**
  Project documentation (this file and its siblings), repository initialized. Next:
  backend (`uv` + FastAPI) and frontend (Next.js) skeletons, `docker-compose.yml` for
  Postgres + Qdrant, a single health-check endpoint end to end, CI running lint/typecheck
  on empty-but-real projects. Goal: prove the stack wires together before any feature
  exists.

- [ ] **Phase 1 — Knowledge Bases and ingestion**
  CRUD for Knowledge Bases. PDF upload with the copyright confirmation checkbox
  (`docs/TERMS.md`). Parsing → chunking → embedding → upsert into a per-Knowledge-Base
  Qdrant collection. Paper metadata extraction (title/authors/year/venue). The Copyright
  Guardrail signal on ingestion. No chat yet — this phase is "can I build a Knowledge
  Base and see its Papers listed with metadata."

- [ ] **Phase 2 — The question path**
  The graph's `load_memory` → `input_guardrail` → `router` → `retrieve_context` →
  `generate_answer` → `output_guardrail` → `save_memory` path, for the `question` intent
  only. Postgres-backed queue, worker, SSE streaming. Decision Engine (structured output,
  not a paid service) powering the guardrails and router. Goal: ask a question, get a
  grounded, cited, streamed answer.

- [ ] **Phase 3 — The task path (agent + actions)**
  `agent` node with the tool-calling loop: `search_knowledge_base`, `get_paper_metadata`,
  `generate_literature_review`, `suggest_next_steps`. The Confirmation Gate
  (interrupt/resume) before `generate_literature_review` and before Knowledge-Base
  deletion.

- [ ] **Phase 4 — Memory and the retry loop**
  Semantic, episodic and procedural memory, written at `save_memory` and read at
  `load_memory`. The single-retry-then-Clarification-Request behavior on output-guardrail
  rejection.

- [ ] **Phase 5 — Observability and evals**
  Langfuse Cloud wired into every graph invocation and Decision Engine call. Three golden
  datasets and eval runs (RAG recall/MRR, agent intent/action/outcome, judge calibration
  against human labels).

- [ ] **Phase 6 — Frontend and deploy**
  Full Next.js UI: Knowledge Base manager, chat with streaming and step indicators,
  Review viewer, Confirmation Gate UI. Containerized deploy docs (equivalent of the
  reference's Railway guide, provider TBD).

## Where each roadmap phase comes from

Phases 2–5 are a direct application of the concepts captured during study (LLM/SLM model
roles, structured output, the agent harness, embeddings and hybrid retrieval, RAG,
memory, tool calling, human-in-the-loop/guardrails, observability and evals) to this
project's domain — see the root `CLAUDE.md` for how this project fits into the broader
study plan.
