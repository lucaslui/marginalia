# Marginalia

An open-source, low-cost AI assistant for researchers. A Researcher uploads the PDFs of
papers for one research area into a Knowledge Base; the Assistant answers questions
grounded in that Knowledge Base, drafts structured Literature Reviews, and suggests next
research steps by analyzing coverage gaps across the ingested Papers. Vocabulary in
[docs/GLOSSARY.md](docs/GLOSSARY.md); decisions in [docs/adr](docs/adr); full spec in
[docs/SPEC.md](docs/SPEC.md).

> **Status: Phase 0 — scaffolding.** Backend, frontend and infra are wired together end
> to end (a health check rendered in the browser); no real feature yet. See
> [docs/ROADMAP.md](docs/ROADMAP.md) for what's built and what's next.

## Running locally

```bash
docker compose up -d                              # Postgres + Qdrant
uv run --project backend marginalia api           # http://localhost:8000
cd frontend && npm install && npm run dev          # http://localhost:3000
```

See [backend/README.md](backend/README.md) and [frontend/README.md](frontend/README.md)
for tests, lint and type-checking.

## The graph (planned)

```mermaid
flowchart TD
    START([Researcher message]) --> LM[load_memory]
    LM --> GI[input_guardrail<br/>Decision Engine: manipulation, out of scope, sensitive data]
    GI -- blocked: fixed response --> SM
    GI --> RO[router<br/>Decision Engine: question / task / needs_more_context]
    RO -- question --> RC[retrieve_context<br/>hybrid search in Qdrant]
    RC --> GA[generate_answer<br/>generator, no tools]
    RO -- task --> AG[agent<br/>generator + 4 actions]
    RO -- needs_more_context --> CR[fixed response: ask for more papers/detail]
    AG -- calls an action --> AG
    AG -. generate_literature_review or delete Knowledge Base:<br/>Confirmation Gate, interrupt / resume .-> AG
    GA --> GO[output_guardrail<br/>Decision Engine: outside context, fabricated citation]
    AG --> GO
    GO -- approved --> SM[save_memory<br/>worker: facts, episode, summary]
    GO -- rejected, 1st time: retry with the critique --> GA
    GO -- rejected, 1st time: retry with the critique --> AG
    GO -- rejected, 2nd time --> CR
    CR --> SM
    SM --> END([response])
```

The retry to the generating node happens once: on the `question` path it goes back to
`generate_answer`, on the `task` path to `agent`. A second rejection returns a
Clarification Request instead of escalating to a human — there is no separate operator
role in v1 (see [ADR 0004](docs/adr/0004-human-in-the-loop-without-an-operator-role.md)).

## The infrastructure (planned)

```mermaid
flowchart LR
    FE[frontend<br/>React + Vite] -- REST + SSE --> API[api<br/>FastAPI]
    API -- enqueue job, 202 --> PG[(Postgres<br/>queue, messages, confirmation gate,<br/>checkpointer and LangGraph store)]
    PG -- LISTEN + SKIP LOCKED --> WK[worker<br/>runs the graph]
    WK -- NOTIFY per Conversation --> PG
    PG -- LISTEN --> API
    WK --> QD[(Qdrant<br/>hybrid search, one collection per Knowledge Base)]
    WK --> LLM[Anthropic, OpenAI and Groq<br/>generator, worker, judge, Decision Engine]
    WK --> LF[Langfuse Cloud<br/>traces]
    API --> QD
```

No Redis or dedicated broker: the queue, idempotency and the SSE stream live in
Postgres (see [docs/spec/decisions/queueing-and-streaming.md](docs/spec/decisions/queueing-and-streaming.md)).

## Stack

Backend: Python 3.12, FastAPI, LangGraph, `uv`. Frontend: React, Vite, TypeScript. Data:
Postgres, Qdrant. LLMs: Anthropic (generator, Decision Engine), OpenAI (judge) and Groq
(worker), swappable per environment variable. Observability: Langfuse Cloud. All open
source
except pay-as-you-go LLM API usage — no required paid infrastructure.

## Why this exists

Built as a hands-on portfolio project while specializing in AI Engineering: an
end-to-end system (agent orchestration, hybrid RAG, memory, human-in-the-loop,
guardrails, a job queue with idempotency, streaming, observability, calibrated evals,
containerized deploy) applied to a genuinely useful, non-commercial problem — helping
researchers get grounded answers and literature reviews from papers they actually have,
instead of a model's possibly-outdated training data.

## Copyright and uploaded content

See [docs/TERMS.md](docs/TERMS.md): the Researcher who uploads a paper is responsible
for having the right to process it; Marginalia only stores extracted text and
embeddings for that Researcher's own retrieval, never redistributes the original PDF,
and lets a Researcher delete their content at any time.

## License

[MIT](LICENSE).
