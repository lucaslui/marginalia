# Marginalia — project context

## What this is

An open-source AI assistant for researchers, built as a hands-on AI Engineering
portfolio project (not commercial). Full spec in [docs/SPEC.md](docs/SPEC.md) and
[docs/spec/](docs/spec) (user stories, implementation decisions by domain concept,
testing decisions, out of scope), vocabulary in [docs/GLOSSARY.md](docs/GLOSSARY.md),
decisions in [docs/adr](docs/adr), phased plan in [docs/ROADMAP.md](docs/ROADMAP.md).

This project is one of several that come out of a broader personal study of Python and
AI Engineering; see the study repository's own `CLAUDE.md` one level up for that wider
context. This file is scoped to Marginalia itself.

## Conventions

- **Domain language: English.** Identifiers, folder names, docs and UI copy all use the
  terms in `docs/GLOSSARY.md` — no mixed-language identifiers.
- **Organize by domain concept, not by layer**: a top-level module per concept (graph,
  rag, ingestion, memory, guardrails, router, actions, queue, api, observability, evals),
  each with its own short README once code exists, mirroring how `docs/spec/decisions/`
  is organized, one file per concept. The graph module may import from the others; the
  others never import from the graph.
- **No invented scope.** Every feature should trace back to a user story in
  `docs/spec/user-stories.md` or a roadmap phase in `docs/ROADMAP.md` — this is a
  portfolio project with a deliberately bounded v1, not an open-ended one.
- **Low cost, no required paid infrastructure** beyond pay-as-you-go LLM API usage (see
  [ADR 0001](docs/adr/0001-cheap-llm-instead-of-paid-decision-service.md) and
  [ADR 0002](docs/adr/0002-three-model-roles-openai-and-groq.md)). Before adding any new
  external dependency, check whether it has a required paid tier — if so, it needs an ADR
  explaining why it's worth the exception.
- **Every architectural decision gets an ADR** in `docs/adr/`, same compact
  one-paragraph format as the existing four: context, decision and consequence in one
  dense paragraph, no template boilerplate.
- **Tests exercise the two seams described in `docs/spec/testing.md`** (the compiled
  graph with fake models, and the HTTP API against real Postgres/Qdrant with a fake
  executor) — avoid testing internal structure directly when a seam test can cover the
  same behavior.
- **Every phase ships backend and frontend together** (see `docs/ROADMAP.md`) — no phase
  of pure backend work with the UI deferred to the end.

## Development workflow

Three subagents in `.claude/agents/` carry out the work:

- **`developer`** implements a task on its own branch off `main`, named `task/<short-slug>`,
  then opens a pull request to `main`.
- **`reviewer`** reviews that pull request's diff against this file, `docs/adr/` and
  `docs/GLOSSARY.md` — read-only, reports findings, never edits.
- **`tester`** checks out the task branch locally, runs backend and frontend together,
  exercises the two testing seams, and — once a frontend exists — drives the running app
  through a real browser with the Playwright MCP tools to validate the task end to end.

A task merges into `main` only once both `reviewer` and `tester` have approved it.

## Stack (see root `README.md` for the full picture)

Backend: Python 3.12, `uv`, FastAPI, LangGraph. Frontend: Next.js, TypeScript. Postgres
+ Qdrant via Docker Compose locally. OpenAI + Groq for LLMs, Langfuse Cloud for traces.

## Current status

Documentation phase only (Phase 0 in `docs/ROADMAP.md`) — no application code yet. Next
step is the backend/frontend skeleton and `docker-compose.yml` described there.
