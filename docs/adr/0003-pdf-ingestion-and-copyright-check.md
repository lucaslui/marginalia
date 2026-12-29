---
status: Accepted
date: 2026-12-29
---

# PDF ingestion with an explicit copyright confirmation, not a silent assumption

A knowledge base seeded only from documents a team itself wrote and owns never has to
consider where the content legally came from. Marginalia's whole premise is the
opposite: Researchers upload papers they did not write, so the
question of who may process what has to be answered explicitly, per upload, not assumed
away. The decision is to require an explicit confirmation checkbox at upload time
("I have the right to process this document"), recorded with a timestamp, before
ingestion starts — making the Researcher the party who makes and owns that judgment (see
`docs/TERMS.md`). On top of that baseline, a Copyright Guardrail inspects the PDF at
ingestion for signals of a paywalled/closed source (publisher DRM metadata, a copyright
notice inconsistent with an open-access claim) and asks the Researcher to re-confirm when
such a signal is found. The guardrail is a best-effort heuristic, not a legal
determination: it never blocks silently and never substitutes its judgment for the
Researcher's. The alternative of ingesting without any confirmation step was rejected
because it would make the system, not the Researcher, the party implicitly asserting the
content was lawfully processed.
