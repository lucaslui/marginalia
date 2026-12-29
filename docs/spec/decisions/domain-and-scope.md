# Implementation Decisions — Domain and scope (v1)

Part of [the spec](../../SPEC.md).

Single-tenant per deployment (no multi-user accounts in v1 — see
[Out of Scope](../out-of-scope.md)). A Researcher works with one or more Knowledge
Bases, each scoped to a research area. A Paper's metadata is extracted automatically at
ingestion (title, authors, year, venue) with a frontmatter-equivalent stored alongside
its chunks for filtering. A Conversation is always scoped to exactly one Knowledge Base.
