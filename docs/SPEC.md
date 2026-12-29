# Spec: Marginalia

Vocabulary: see [GLOSSARY.md](GLOSSARY.md). Architecture decisions: see [adr/](adr).

This file holds the stable parts of the spec — what the problem is and what the
solution is. The parts that grow with every roadmap phase live in [spec/](spec),
split the same way the code itself is: one file per concern, so a task touches only
the file for the concern it's changing.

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

## The rest of the spec

- [User Stories](spec/user-stories.md)
- Implementation Decisions, by domain concept:
  [Domain and scope](spec/decisions/domain-and-scope.md) ·
  [Models](spec/decisions/models.md) ·
  [Graph](spec/decisions/graph.md) ·
  [Actions](spec/decisions/actions.md) ·
  [Human-in-the-loop](spec/decisions/human-in-the-loop.md) ·
  [Ingestion and copyright](spec/decisions/ingestion-and-copyright.md) ·
  [RAG](spec/decisions/rag.md) ·
  [Queueing and streaming](spec/decisions/queueing-and-streaming.md) ·
  [Observability](spec/decisions/observability.md) ·
  [Evals](spec/decisions/evals.md) ·
  [Repository and operation](spec/decisions/repository-and-operation.md)
- [Testing Decisions](spec/testing.md)
- [Out of Scope (v1)](spec/out-of-scope.md)

## Adding to the spec

- A new user story goes in `spec/user-stories.md`, under the right persona heading.
- A new implementation decision for a concept that already has a file goes in that
  file (`spec/decisions/<concept>.md`).
- A decision for a concept with no file yet — currently `memory`, `guardrails`,
  `router` and `api` have no decisions file of their own; what little exists about them
  today lives inside `spec/decisions/graph.md` — create `spec/decisions/<concept>.md`
  once there's enough to say about it to earn its own file, and move the relevant
  paragraph out of wherever it was folded in. Add the new concept to the module lists in
  root `CLAUDE.md` and the agent/skill files that repeat it, if it isn't there already.
- A decision that's architectural, not just a spec detail (see root `CLAUDE.md`'s
  "every architectural decision gets an ADR"), also gets an entry in `docs/adr/` — see
  `docs/adr/README.md`.
- Something explicitly not being built goes in `spec/out-of-scope.md`.
