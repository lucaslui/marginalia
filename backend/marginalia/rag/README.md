# rag

Qdrant mechanics only: embedding, chunking, collection naming, indexing. One Qdrant
collection per Knowledge Base (`collection.py`), hybrid-ready from the start — dense
(`embedders.py`'s `DenseEmbedder`, fastembed MiniLM) and sparse (`SparseEmbedder`,
fastembed BM25) vectors stored side by side per point (`index.py`), fused by RRF at
retrieval time (Phase 2 — no search code lives here yet). Chunking
(`chunkers.py`) splits by document structure (headings) where `marginalia.ingestion.pdf`
detected one, falling back to recursive chunking otherwise.

`marginalia.ingestion` imports from this module to embed and upsert Papers, and to
delete one Paper's points (`index.py`'s `delete_paper_chunks`, filtered by the `paper_id`
payload field so deleting one Paper never touches its siblings' points in the same
Knowledge Base collection); this module never imports from `ingestion` or `graph` (see
root `CLAUDE.md`'s module-dependency rule). See ADR 0006 for why fastembed (dense +
sparse) over a paid embedding API, and `docs/spec/decisions/rag.md` for the retrieval
design this feeds.
