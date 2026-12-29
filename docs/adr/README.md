# Architecture Decision Records

Same compact format throughout: context, decision and consequence in one dense
paragraph, no template boilerplate (see root `CLAUDE.md`). Each file's frontmatter
carries its `status` (`Accepted` or `Superseded by NNNN`) and the `date` it was
accepted — update both when a later decision replaces an earlier one, and add a
one-line note to the superseded file pointing at the one that replaces it.

| # | Decision | Status | Date |
|---|---|---|---|
| [0001](0001-cheap-llm-instead-of-paid-decision-service.md) | Cheap LLM with structured output instead of a paid decision service | Accepted | 2026-12-29 |
| [0002](0002-three-model-roles-openai-and-groq.md) | Three model roles: generator, worker and judge, on OpenAI and Groq | Accepted | 2026-12-29 |
| [0003](0003-pdf-ingestion-and-copyright-check.md) | PDF ingestion with an explicit copyright confirmation, not a silent assumption | Accepted | 2026-12-29 |
| [0004](0004-human-in-the-loop-without-an-operator-role.md) | Human-in-the-loop without a separate operator role | Accepted | 2026-12-29 |
