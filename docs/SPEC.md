# Spec: Marginalia

Vocabulary: see [GLOSSARY.md](GLOSSARY.md). Architecture decisions: see [adr/](adr).

## Problem Statement

A researcher starting a new topic accumulates a pile of PDFs and has to manually read,
cross-reference and synthesize them before they can write a related-work section or spot
what hasn't been tried yet. General-purpose chat assistants don't help much here: they
either hallucinate citations from training-data memory, or lose track of the specific
set of papers the researcher actually has once the conversation gets long. There isn't
an open, self-hostable, low-cost tool that lets a researcher build a knowledge base out
of *their own* papers and get grounded answers, reviews and suggestions strictly from
that set — most existing "chat with your PDFs" tools are either toy notebooks or closed
products with per-seat pricing.

## Solution

Marginalia is a chatbot assistant for researchers. A Researcher uploads the PDFs of
papers for one research area into a Knowledge Base; the Assistant answers questions
grounded in that Knowledge Base via hybrid RAG, generates structured Literature Reviews
citing the ingested Papers, and suggests next research steps by analyzing coverage gaps
across them. Behind the chat: a LangGraph graph, three model roles (generator, judge,
worker), a cheap-LLM-with-structured-output Decision Engine for routing/guardrails
instead of a paid classification service, Qdrant for hybrid retrieval, Postgres for
memory and the job queue, Langfuse Cloud for traces, and evals scored against golden
datasets with a calibrated judge. Open source, no required paid infrastructure beyond
pay-as-you-go LLM API usage.

## User Stories

### Researcher — building a Knowledge Base

1. As a Researcher, I want to create a Knowledge Base for a research area, so that
   retrieval never mixes papers from unrelated topics.
2. As a Researcher, I want to upload one or more PDFs into a Knowledge Base, so that the
   Assistant can answer questions grounded in them.
3. As a Researcher, I want to confirm, per upload, that I have the right to process this
   PDF (open license, fair use, or my own authorization), so that the responsibility for
   that judgment is explicit and mine, not an assumption the system makes silently.
4. As a Researcher, I want ingestion to extract title/authors/year/venue automatically,
   so that I don't have to hand-type metadata for every paper.
5. As a Researcher, I want to see ingestion progress and be told if a PDF failed to
   parse, so that I know my Knowledge Base is actually complete.
6. As a Researcher, I want to delete a Paper or an entire Knowledge Base, with an
   explicit confirmation step, so that I don't lose material by an accidental click.

### Researcher — using the Assistant

7. As a Researcher, I want to ask a question and get an answer grounded only in my
   Knowledge Base, with the specific Papers cited, so that I can trust it isn't
   fabricating a citation.
8. As a Researcher, I want to see the response streaming token by token, so the chat
   feels responsive on long answers.
9. As a Researcher, I want to see what the Assistant is currently doing (searching the
   Knowledge Base, drafting a Review), so I understand why a request is taking a while.
10. As a Researcher, I want to ask for a Literature Review of my Knowledge Base (or a
    subset of it) and receive a structured, citation-backed document, so I can use it as
    a draft for a related-work section.
11. As a Researcher, I want to confirm before the Assistant starts generating a
    Literature Review, since it is a slower/costlier action, so I don't trigger it by
    accident.
12. As a Researcher, I want to ask for Suggestions of next research steps based on gaps
    across my Papers, so I get a starting point for what to investigate next.
13. As a Researcher, I want the Assistant to ask me for more Papers or more context
    instead of guessing, when my Knowledge Base doesn't cover my question.
14. As a Researcher, I want the Assistant to remember my stated preferences (citation
    style, level of detail, tone) across Conversations, so I don't repeat them every
    time.
15. As a Researcher, I want the Assistant to remember the outcome of past Conversations
    about this Knowledge Base, so follow-up questions have continuity.
16. As a Researcher, I want my Conversation to keep working if my connection drops
    mid-stream, so I don't lose a long answer.

### Maintainer of this repository (portfolio reader)

17. As a reader, I want a root README with the graph diagram, infrastructure diagram, how
    to run it, and an index in teaching order, so I can understand the system in one
    pass.
18. As a reader, I want the glossary and ADRs linked, so I understand *why* each decision
    was made, not just what the code does.
19. As a reader, I want tests and CI to pass without needing any paid API key, so I can
    verify correctness without spending money.
20. As a reader, I want an example env file, so I know exactly what to configure to run
    it myself.

## Implementation Decisions

### Domain and scope (v1)

Single-tenant per deployment (no multi-user accounts in v1 — see Out of Scope). A
Researcher works with one or more Knowledge Bases, each scoped to a research area. A
Paper's metadata is extracted automatically at ingestion (title, authors, year, venue)
with a frontmatter-equivalent stored alongside its chunks for filtering. A Conversation
is always scoped to exactly one Knowledge Base.

### Models (see `adr/0001` and `adr/0002`)

Three named roles from a model factory, swappable per environment variable: generator
(OpenAI, cheap tier), worker (Groq, free/cheap open-weights model), judge (OpenAI, used
only by evals, never in production traffic). The Decision Engine is a fourth, narrower
use of the generator-tier provider: structured-output calls (Pydantic schema) answering
typed yes/no or multiple-choice questions for guardrails, routing and the confirmation
gate — not a separate service.

### Graph

Nodes, in order: `load_memory` (semantic/episodic/procedural recall for this
Researcher+Knowledge Base) → `input_guardrail` (Decision Engine: manipulation attempt,
out-of-scope, sensitive data) → `router` (Decision Engine: `question` / `task` /
`needs_more_context`) → on `question`: `retrieve_context` (hybrid search) +
`generate_answer`; on `task`: `agent` (tool-calling loop over the four Actions,
`generate_literature_review` and Knowledge-Base-deletion go through the
`confirmation_gate` first); on `needs_more_context`: fixed response asking for more
Papers/detail → `output_guardrail` (Decision Engine: claims outside retrieved context,
fabricated citation) → `save_memory`. A single retry to the generating node happens on
output-guardrail rejection; a second rejection returns a Clarification Request instead
of escalating to a human (there is no separate operator role in v1).

### Actions (tools)

`search_knowledge_base` (hybrid retrieval, same retriever the `question` path uses),
`get_paper_metadata` (reads already-ingested metadata), `generate_literature_review`
(worker drafts sections, generator assembles/polishes, always confirmation-gated),
`suggest_next_steps` (worker analyzes coverage across Paper metadata + retrieved
chunks, generator writes the final suggestions).

### Human-in-the-loop (see `adr/0004`)

The Confirmation Gate pauses the graph via LangGraph's interrupt/resume before a
Literature Review generation or a Knowledge-Base deletion, and resumes once the
Researcher confirms via the API — there is no separate approver; the Researcher
confirms their own critical actions. This keeps the interrupt/resume mechanism from the
reference architecture without inventing an operator role the product doesn't have.

### Ingestion and copyright (see `adr/0003`, `docs/TERMS.md`)

Upload requires an explicit per-Paper confirmation checkbox ("I have the right to
process this document") recorded with a timestamp before ingestion starts. The Copyright
Guardrail inspects the PDF for signals of a paywalled/closed source (e.g. publisher DRM
metadata, a copyright notice inconsistent with an open-access claim) and surfaces a
warning requiring the Researcher to re-confirm before proceeding; it never blocks
silently and never makes the legal judgment itself. Only extracted text and embeddings
are stored for retrieval — the system does not redistribute the original PDF.

### RAG

Qdrant as the single retrieval index, one collection per Knowledge Base. Hybrid search
(dense + sparse, fused) over the Papers of that Knowledge Base only. Chunking by
document structure (headings/sections) where available, falling back to recursive
chunking. Each chunk carries Paper id, title and section as payload for citation.

### Queueing and streaming

Same pattern as the reference architecture: Postgres-backed queue (no Redis), a worker
process consuming jobs, SSE for streaming tokens/tool-calls/step-events back to the
Researcher, idempotent on a client-generated message id.

### Observability

Langfuse Cloud. Each Conversation is a session; Decision Engine calls are logged as
spans with their structured output as metadata.

### Evals

Three golden datasets, same shape as the reference: RAG (question, expected Paper,
reference answer), agent (message, expected intent/Action/outcome), judge calibration
(human-labeled Review or answer quality). Recall@k/MRR for RAG; intent/Action/outcome
match plus judge verdict for the agent; TPR/TNR/confusion matrix for calibration.

### Repository and operation

Monorepo for this project (backend Python/uv/FastAPI, frontend Next.js/TypeScript),
organized by domain concept like the reference architecture (graph, rag, ingestion,
memory, guardrails, router, actions, queue, api, observability, evals). Domain
identifiers in English throughout (see Decisions in the root `CLAUDE.md` for why this
differs from the reference it's modeled on). Docker Compose for local Postgres + Qdrant.

## Testing Decisions

Same two seams as the reference architecture: (1) the compiled graph invoked with fake
models and a fake Decision Engine returning fixed structured outputs, over an in-memory
checkpointer/store — exercises routing, guardrails, the confirmation gate and
interrupt/resume without spending a token; (2) the HTTP API against real Postgres and
Qdrant (via docker-compose) with the graph replaced by a fake executor emitting known
events — exercises the queue, idempotency, SSE and the confirmation-gate API contract.
Unit tests below that only where isolated logic deserves it (chunkers, the
structured-output-to-filter translation, guardrail/gate thresholds). CI runs without any
paid API key, same as the reference.

## Out of Scope (v1)

Multi-tenant accounts (single Researcher per deployment for now). Real-time
collaborative Knowledge Bases shared between multiple researchers. Any human
operator/reviewer role — the Researcher is the only human in the loop. Non-PDF ingestion
formats (HTML, DOCX, LaTeX source). Multi-turn eval scenarios. Fine-tuning any model.
Self-hosted Langfuse. Redis or any dedicated broker. Automatic conflict resolution when
two Papers disagree (the Assistant surfaces the disagreement instead of picking a side).
