# Implementation Decisions — Ingestion and copyright

Part of [the spec](../../SPEC.md). See
[ADR 0003](../../adr/0003-pdf-ingestion-and-copyright-check.md) and
[docs/TERMS.md](../../TERMS.md).

Upload requires an explicit per-Paper confirmation checkbox ("I have the right to
process this document") recorded with a timestamp before ingestion starts. The Copyright
Guardrail inspects the PDF for signals of a paywalled/closed source (e.g. publisher DRM
metadata, a copyright notice inconsistent with an open-access claim) and surfaces a
warning requiring the Researcher to re-confirm before proceeding; it never blocks
silently and never makes the legal judgment itself. Only extracted text and embeddings
are stored for retrieval — the system does not redistribute the original PDF.
