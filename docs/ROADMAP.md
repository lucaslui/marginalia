# Roadmap

This is a multi-week build, not a single sprint. Every phase ships backend and frontend
together — a thin full vertical slice first, then thicken it — rather than a block of
pure backend work with the UI deferred to the end. Progress should always be visible in
the browser, not just in test output.

Every task lives on its own branch off `main` (`task/<short-slug>`), goes through a pull
request, and merges only once the `reviewer` agent has approved the code and the
`tester` agent has approved the behavior — checked out and run locally, backend and
frontend together, with Playwright driving the browser once there's a UI to drive.

- [x] **Phase 0 — Scaffolding (this week)**
  Project documentation (this file and its siblings), repository initialized. Next:
  backend (`uv` + FastAPI) and frontend (Next.js) skeletons, `docker-compose.yml` for
  Postgres + Qdrant, a single health-check endpoint rendered on a page end to end, CI
  running lint/typecheck on every pull request. Goal: prove the stack wires together,
  branch to branch, before any feature exists.

- [ ] **Phase 1 — Knowledge Bases and ingestion**
  Backend: CRUD for Knowledge Bases. PDF upload with the copyright confirmation checkbox
  (`docs/TERMS.md`). Parsing → chunking → embedding → upsert into a per-Knowledge-Base
  Qdrant collection. Paper metadata extraction (title/authors/year/venue). The Copyright
  Guardrail signal on ingestion. Frontend: a Knowledge Base manager — create a Knowledge
  Base, upload a PDF, see its Papers listed with metadata and the Copyright Guardrail's
  verdict. No chat yet — by the end of this phase you can open the browser and see a
  Knowledge Base you actually built.

- [ ] **Phase 2 — The question path**
  Backend: the graph's `load_memory` → `input_guardrail` → `router` → `retrieve_context`
  → `generate_answer` → `output_guardrail` → `save_memory` path, for the `question`
  intent only. Postgres-backed queue, worker, SSE streaming. Decision Engine (structured
  output, not a paid service) powering the guardrails and router. Frontend: a chat page —
  ask a question against a Knowledge Base, watch a grounded, cited answer stream in.

- [ ] **Phase 3 — The task path (agent + actions)**
  Backend: `agent` node with the tool-calling loop: `search_knowledge_base`,
  `get_paper_metadata`, `generate_literature_review`, `suggest_next_steps`. The
  Confirmation Gate (interrupt/resume) before `generate_literature_review` and before
  Knowledge-Base deletion. Frontend: a Review viewer for generated Literature Reviews, and
  a Confirmation Gate dialog the Researcher approves or cancels from the chat.

- [ ] **Phase 4 — Memory and the retry loop**
  Backend: semantic, episodic and procedural memory, written at `save_memory` and read at
  `load_memory`. The single-retry-then-Clarification-Request behavior on output-guardrail
  rejection. Frontend: a Clarification Request renders as a normal assistant message
  asking for more context, so a rejected answer never looks like a silent failure.

- [ ] **Phase 5 — Observability and evals**
  Langfuse Cloud wired into every graph invocation and Decision Engine call. Three golden
  datasets and eval runs (RAG recall/MRR, agent intent/action/outcome, judge calibration
  against human labels). No new user-facing UI this phase — the payoff is confidence in
  the four phases before it, not a visible feature.

- [ ] **Phase 6 — Polish and deploy**
  Streaming step indicators, loading and error states, a responsive layout pass across
  the UI built in Phases 1–4. Containerized deploy docs (provider TBD).

## Where each roadmap phase comes from

Phases 2–5 are a direct application of the concepts captured during study (LLM/SLM model
roles, structured output, the agent harness, embeddings and hybrid retrieval, RAG,
memory, tool calling, human-in-the-loop/guardrails, observability and evals) to this
project's domain — see the root `CLAUDE.md` for how this project fits into the broader
study plan.
