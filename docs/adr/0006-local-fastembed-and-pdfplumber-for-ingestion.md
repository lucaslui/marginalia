---
status: Proposed
date: 2026-12-29
---

# Local fastembed (dense + sparse) and pdfplumber for PDF ingestion

`docs/spec/decisions/rag.md` calls for hybrid search (dense + sparse, fused) and chunking
by document structure where available, but leaves the embedding and PDF-parsing
libraries open. For embeddings, the decision is fastembed running locally (ONNX, CPU):
a dense multilingual MiniLM model plus a sparse BM25 model, both fused by RRF at
retrieval time — no OpenAI embedder and no ColBERT reranker/multivector, since
`rag.md` asks only for dense+sparse RRF fusion, nothing more, and ADR 0001's cost
philosophy (cheap/local over a paid service wherever the quality bar allows it) argues
against a per-token embedding API when a local model is free and fast enough for a
single-tenant portfolio project. For PDF parsing, the decision is `pdfplumber` (MIT
license, no required paid tier): unlike a plain-text extractor, it exposes per-character
font-size data, which the structure-based chunker needs to detect headings and fall back
to recursive chunking only when no structure is found, per `rag.md`. The consequence is
one dependency surface (`fastembed`, `pdfplumber`) that needs no API key and runs
entirely offline after each model's one-time download, at the cost of a Python-only,
CPU-bound embedding path that would need revisiting if retrieval quality or latency ever
demanded a hosted embedding/reranking service instead.
