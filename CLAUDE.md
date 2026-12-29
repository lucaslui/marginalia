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
  others never import from the graph. `backend/marginalia/core/` is the one exception:
  cross-cutting infrastructure (settings) that doesn't belong to any single concept.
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

## Roles

**Lucas is the tech lead.** Product and architecture decisions — what belongs in
`docs/spec/user-stories.md` or `docs/spec/out-of-scope.md`, what gets an ADR and whether
to accept one, and what order `docs/ROADMAP.md` phases happen in — are upstream, his
call. That means:

- A new user story or a scope change isn't something an agent adds on its own judgment;
  propose it and wait for Lucas to accept it into the spec.
- A new ADR an agent drafts starts at **`status: Proposed`**, not `Accepted` — see
  `docs/adr/README.md`. It becomes `Accepted` once Lucas confirms it, not automatically
  once it's written.

Everything downstream of an accepted story/ADR/phase — implementation, code review,
testing — is the agents' job to carry out with as little hand-holding as that allows.

## Development workflow

Three subagents in `.claude/agents/` carry out the downstream work:

- **`developer`** implements a task on its own branch off `main`, named `task/<short-slug>`,
  then opens a pull request to `main`.
- **`reviewer`** reviews that pull request's diff against this file, `docs/adr/` and
  `docs/GLOSSARY.md` — read-only, reports findings, never edits.
- **`tester`** checks out the task branch locally, runs backend and frontend together,
  exercises the two testing seams, and — once a frontend exists — drives the running app
  through a real browser with the Playwright MCP tools to validate the task end to end.

The two gates run **in sequence, not in parallel**: `reviewer` goes first against the
open pull request; `developer` iterates on its findings (pushing more commits to the
same branch) until `reviewer` approves. Only then does `tester` run against the
approved code. A task merges into `main` once both have approved — `tester` never
starts against a diff `reviewer` hasn't already cleared, so its (costlier, slower)
end-to-end run doesn't need repeating after a review-driven fix. This gate covers
correctness and convention compliance within already-accepted scope — it doesn't
substitute for Lucas accepting a new story, ADR or phase ordering in the first place.

Once a task's PR merges, **stop and ask Lucas before starting the next task** — even
one that's already part of an approved multi-task breakdown (e.g. Phase 1's sequence of
tasks). A merge is a checkpoint, not a cue to auto-chain into the next branch.

## Stack (see root `README.md` for the full picture)

Backend: Python 3.12, `uv`, FastAPI, LangGraph. Frontend: React, Vite, TypeScript.
Postgres + Qdrant via Docker Compose locally. OpenAI + Groq for LLMs, Langfuse Cloud for
traces.

## Current status

Phase 0 in `docs/ROADMAP.md`: backend, frontend and infra wired end to end (a health
check rendered in the browser) — no real feature yet. Next step is Phase 1 (Knowledge
Bases and ingestion).
