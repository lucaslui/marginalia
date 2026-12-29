# Implementation Decisions — Actions (tools)

Part of [the spec](../../SPEC.md).

`search_knowledge_base` (hybrid retrieval, same retriever the `question` path uses),
`get_paper_metadata` (reads already-ingested metadata), `generate_literature_review`
(worker drafts sections, generator assembles/polishes, always confirmation-gated),
`suggest_next_steps` (worker analyzes coverage across Paper metadata + retrieved
chunks, generator writes the final suggestions).
