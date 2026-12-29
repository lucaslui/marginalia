# Cheap LLM with structured output instead of a paid decision service

The reference architecture this project is modeled on uses a paid third-party service
for all fast, calibrated decisions (guardrails, routing, the approval gate) so that the
LLM never has to "decide," only "write." That separation is worth keeping, but the paid
service is not, since this project's explicit goal is low cost and no required paid
infrastructure beyond pay-as-you-go LLM usage. The Decision Engine is instead a
structured-output call (Pydantic schema, forced JSON) on the same cheap generator-tier
model already used elsewhere, answering narrow typed questions (yes/no, multiple choice)
rather than writing prose. This is slower and less calibrated than a dedicated
classification service would be, but keeps the architecture to three LLM providers
total (OpenAI, Groq, and whichever embedding model is chosen) instead of four, and costs
only the handful of extra tokens per structured-output call. If false-positive/negative
rates on guardrails or routing turn out to matter once evals exist, a small local
classifier (see the evals in `docs/ROADMAP.md`, Phase 5) is the fallback, not a return to
a paid service.
