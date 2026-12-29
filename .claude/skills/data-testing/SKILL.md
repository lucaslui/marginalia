---
name: data-testing
description: Use when testing Marginalia's ingestion and RAG quality — chunking, embeddings, per-Knowledge-Base Qdrant isolation, hybrid search, and the golden-dataset evals from docs/ROADMAP.md Phase 5.
---

# Data and retrieval testing

Covers the parts of `docs/spec/decisions/ingestion-and-copyright.md` and
`docs/spec/decisions/rag.md` that a pass/fail seam test can't judge on its own —
retrieval *quality*, not just "it returned something."

## Ingestion

- Unit-test the chunker and the structured-output-to-filter translation directly against
  fixed fixture text (per `docs/spec/testing.md`'s unit-test carve-out) — deterministic
  inputs, deterministic expected chunks/filters.
- **Isolation**: a Knowledge Base's Qdrant collection never returns another Knowledge
  Base's chunks — seed two Knowledge Bases with distinguishable content and assert a
  query against one never surfaces the other's vectors.
- **Dedup/upsert**: re-ingesting the same Paper doesn't duplicate vectors — ingest twice
  and assert the collection's point count and content are unchanged after the second run.

## Hybrid search

Don't just assert a search returns *something* — construct an example where dense and
sparse retrieval would each rank differently alone, and assert the hybrid fusion actually
changes the ranking versus either one in isolation. That's the only way to know the
fusion is doing something, not just present in the code path.

## Golden-dataset evals (Phase 5, `docs/spec/decisions/evals.md`)

- Keep each golden dataset as version-controlled fixtures, not generated on the fly —
  reproducibility matters more than freshness here.
- **RAG recall/MRR**: assert an explicit numeric threshold per dataset, not just "the eval
  ran without crashing." A regression below the threshold should fail the run.
- **Agent intent/action/outcome**: assert the router picked the right intent and the
  agent called the right action for each labeled example, not just that *an* action was
  called.
- **Judge calibration**: compare the judge's verdict against a small human-labeled set and
  track agreement explicitly. Flag drift (agreement dropping over time or across a model
  change) — don't silently accept whatever the judge currently says as ground truth.
