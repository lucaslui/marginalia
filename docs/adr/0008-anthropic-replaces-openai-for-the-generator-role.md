---
status: Accepted
date: 2027-01-01
---

# Anthropic replaces OpenAI for the generator role

ADR 0002 put the generator role (Researcher-facing answers, Action selection, and — per
`docs/spec/decisions/models.md` — the Decision Engine's structured-output calls, which
ride on the generator tier) on a cheap-tier OpenAI model. Building Phase 2's router and
guardrails, the first real callers of the Decision Engine, is the first point this
actually needs wiring up, and the tech lead's call at that point is a cheap-tier
Anthropic model (`claude-haiku-5-5`) instead: strong structured-output support via
`output_config.format`/`messages.parse()`, and a per-call `effort` knob that lets the
same model serve both a full Researcher-facing answer (default effort) and a
latency-sensitive Decision Engine classification (`effort: "low"`) without needing two
different models for that split. This supersedes ADR 0002 **only for the generator
role** — the worker role stays on Groq, and the not-yet-built judge role (Phase 5) is
still whatever ADR 0002 says until that phase revisits it. The consequence is a third
LLM provider (Anthropic, alongside OpenAI and Groq) instead of keeping ADR 0002's
two-provider footprint, paid for by one fewer model swap later if the judge role
(Phase 5) ends up on the same provider as the generator; `ANTHROPIC_API_KEY` joins
`GROQ_API_KEY` as an optional environment variable (`None` disables the generator role,
matching the project's zero-required-paid-infrastructure stance — nothing in Phase 2
calls the generator role outside of real API wiring, so CI and seam-1 tests never need
it set).
