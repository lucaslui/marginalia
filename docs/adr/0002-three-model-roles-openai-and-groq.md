---
status: Accepted
date: 2026-12-29
---

> Superseded in part by [ADR 0008](0008-anthropic-replaces-openai-for-the-generator-role.md)
> for the generator role only — worker (Groq) and judge (still OpenAI, Phase 5) are
> unaffected.

# Three model roles: generator, worker and judge, on OpenAI and Groq

Not every call to a model needs the same model. The generator (Researcher-facing
answers, Review drafts, Action selection) uses a cheap-tier OpenAI model, chosen for
response quality and structured-output support. The worker (Paper metadata extraction,
Conversation summarization, Review section drafts, Suggestion analysis) uses a
free/cheap open-weights model on Groq, since these are mechanical subtasks that don't
need the generator's quality and run far more often per Conversation. The judge (eval
scoring only, never on production traffic) uses a higher-capability OpenAI model, since
judging quality benefits from more capability and runs rarely. All three roles are
resolved through one model factory, swappable per environment variable, so a Researcher
without a Groq account can point the worker role at OpenAI instead without touching any
code that calls it. This keeps infrastructure
to two providers (OpenAI, Groq) instead of introducing a third just for the worker role.
