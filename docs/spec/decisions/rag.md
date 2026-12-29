# Implementation Decisions — RAG

Part of [the spec](../../SPEC.md).

Qdrant as the single retrieval index, one collection per Knowledge Base. Hybrid search
(dense + sparse, fused) over the Papers of that Knowledge Base only. Chunking by
document structure (headings/sections) where available, falling back to recursive
chunking. Each chunk carries Paper id, title and section as payload for citation.

Embedding and PDF-parsing libraries: local fastembed (dense MiniLM + sparse BM25) and
`pdfplumber` — see [ADR 0006](../../adr/0006-local-fastembed-and-pdfplumber-for-ingestion.md)
(`status: Proposed`, pending Lucas's acceptance).
