---
name: clean-architecture
description: Use when implementing or reviewing the internal structure of a Marginalia backend module (graph, rag, ingestion, memory, guardrails, router, actions, queue, api, observability, evals) — how logic inside a module should depend on external services (LLM providers, Qdrant, Postgres), and where a new external dependency belongs. Load before writing a module's internals, or before wiring in a new vendor SDK.
---

# Clean architecture inside a domain-concept module

Root `CLAUDE.md` already settles the top-level question: organize by domain concept, not
by layer (one module per concept, graph imports from the others, never the reverse). This
skill is about what happens *inside* one of those modules — the classic Clean
Architecture dependency rule, applied at module scale instead of application scale.

## The rule

Within a module, dependencies point inward, toward the module's own logic, never outward
toward a vendor SDK:

- **Domain logic** — the module's actual behavior (how a chunk gets split, what the
  router decides, what the Confirmation Gate requires) — imports no vendor SDK, no
  `fastapi`, no `sqlalchemy`, no `qdrant_client`, no `openai`/`groq` client. It depends
  only on a small `Protocol`/`ABC` defined in the same module (a **port**): `ModelClient`,
  `VectorStore`, `MemoryStore`, whatever the module actually needs.
- **Adapters** implement a port against a real vendor SDK (`QdrantVectorStore`,
  `OpenAIModelClient`). The vendor SDK is imported *only* inside the adapter file/class
  that implements the port — nowhere else in the module.
- **Wiring** — which adapter backs which port, in which environment — happens at the
  edge: a FastAPI `Depends`, the worker's startup, or a test fixture. Domain logic never
  constructs its own adapter; it receives a port implementation from outside.

Dependency direction is always adapter → port ← domain logic. If domain logic needs to
reach out, it calls a method on the port, not the SDK.

## Why this is here, not just general good taste

This is what makes the two testing seams in `docs/spec/testing.md` possible. "Fake models and a
fake Decision Engine" and "the graph replaced by a fake executor" only work because
domain logic talks to a port, so a test can hand it a fake implementation of that same
port instead of the real adapter — without touching the domain logic's code at all. It's
also what ADR 0002's swappable-provider requirement (OpenAI vs. Groq per environment
variable) assumes: the swap happens at the adapter/wiring layer, never inside logic that
decides *what* to ask a model, only *how* to reach one.

## Don't over-apply it

A port earns its place only where something plausibly needs to be swapped or faked — a
real testing seam, or an explicit multi-provider requirement like ADR 0002. Don't wrap a
one-off call to a library that will never have a second implementation or a fake just to
look "clean" — that's the over-engineering root `CLAUDE.md` already warns against. When
in doubt: if nothing in `docs/spec/testing.md`'s testing seams or an ADR needs this
swapped or faked, a direct call is simpler and fine.
