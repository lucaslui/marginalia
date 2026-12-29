---
name: backend-testing
description: Use when writing or running backend tests for Marginalia — the compiled-graph seam from docs/spec/testing.md, pytest/httpx async conventions, and fixtures for fake models and the fake Decision Engine.
---

# Backend testing

Covers seam 1 from `docs/spec/testing.md`: the compiled graph invoked with fake models
and a fake Decision Engine, over an in-memory checkpointer/store.

## Conventions

- `pytest` with `pytest-asyncio` (or `anyio`), matching root `CLAUDE.md`'s stack.
- Test files mirror the `src` layout by domain concept (`tests/graph/`, `tests/rag/`,
  `tests/ingestion/`, …) — not grouped by test type.
- Exercise the FastAPI app through `httpx.AsyncClient` with an ASGI transport, never a
  live server process, for anything that goes through the API.

## Fakes

- **Fake model client**: implements the same port the real OpenAI/Groq adapters
  implement (see `clean-architecture`), returning scripted responses per test — never a
  real network call.
- **Fake Decision Engine**: returns a fixed structured output (a specific guardrail
  verdict, router intent, retry decision) so a test can exercise one exact branch of the
  graph deterministically, instead of depending on what a real model would decide.
- **In-memory checkpointer/store**: LangGraph's built-in in-memory implementations are
  enough here — no Postgres needed for this seam, that's seam 2 (see `worker-testing`).

## What to assert

Assert on the graph's observable behavior — which node ran, what the final state/response
looks like, whether a guardrail blocked or a retry fired — not on internal call counts or
mock call arguments when a behavioral assertion covers the same thing. Narrow unit tests
below the seam are for isolated logic that deserves its own test on its own: chunkers, the
structured-output-to-filter translation, guardrail/gate thresholds.

## CI constraint

Every test in this seam must pass with zero real API keys configured — if a test needs a
real OpenAI/Groq/Qdrant call to pass, it's testing the wrong seam.
