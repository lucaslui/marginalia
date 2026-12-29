---
status: Accepted
date: 2026-12-29
---

# Cheap LLM with structured output instead of a paid decision service

A dedicated third-party classification service for all fast, calibrated decisions
(guardrails, routing, the approval gate) would keep the LLM from ever having to
"decide," only "write" — but that's a paid service this project's explicit goal of low
cost and no required paid infrastructure can't justify. The separation between deciding
and writing is still worth keeping; the paid service isn't. The Decision Engine is
instead a
structured-output call (Pydantic schema, forced JSON) on the same cheap generator-tier
model already used elsewhere, answering narrow typed questions (yes/no, multiple choice)
rather than writing prose. This is slower and less calibrated than a dedicated
classification service would be, but keeps the architecture to three LLM providers
total (OpenAI, Groq, and whichever embedding model is chosen) instead of four, and costs
only the handful of extra tokens per structured-output call. If false-positive/negative
rates on guardrails or routing turn out to matter once evals exist, a small local
classifier (see the evals in `docs/ROADMAP.md`, Phase 5) is the fallback, not a return to
a paid service.
