# Implementation Decisions — RAG

Part of [the spec](../../SPEC.md).

Qdrant as the single retrieval index, one collection per Knowledge Base. Hybrid search
(dense + sparse, fused) over the Papers of that Knowledge Base only. Chunking by
document structure (headings/sections) where available, falling back to recursive
chunking. Each chunk carries Paper id, title and section as payload for citation.
