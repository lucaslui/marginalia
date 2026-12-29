---
name: code-review-checklist
description: Use when reviewing a Marginalia pull request (task/<short-slug> into main) — the full, ordered checklist and reporting format. Read-only — produces findings, never edits code.
---

# Code review checklist

Review in this order: correctness first, then this project's own conventions. A change
that's conventionally perfect but behaviorally wrong is still wrong.

## 0. Scope the diff

Read the PR (via the GitHub pull request tools) or `git diff main...task/<short-slug>`
if it isn't open yet. Don't review more than what actually changed.

## 1. Correctness

Does the change do what its PR description (see `pr-conventions`) claims? Any logic that
looks right but mishandles an edge case, an empty input, a concurrent write, or an error
path the tests don't cover?

## 2. Project conventions (root `CLAUDE.md`)

- **Domain language**: identifiers, folder names, docs and UI copy match
  `docs/GLOSSARY.md` exactly, in English — no mixed-language identifiers.
- **Layering, two levels**:
  - Top-level: one module per domain concept (graph, rag, ingestion, memory,
    guardrails, router, actions, queue, api, observability, evals). Graph may import
    from the others; the others never import from graph.
  - Inside a module: the dependency rule in the `clean-architecture` skill — domain
    logic depends on a port, never a vendor SDK directly; adapters are the only place
    a vendor SDK is imported.
- **No invented scope**: every feature traces to a `docs/spec/user-stories.md` story or a
  `docs/ROADMAP.md` phase that Lucas has already accepted (root `CLAUDE.md`'s "Roles") —
  flag anything that doesn't, and flag a backend-only PR for a phase that calls for
  backend and frontend together.
- **Cost discipline**: no new dependency with a required paid tier without an ADR
  explaining the exception.
- **ADR completeness and status**: a new architectural decision has a matching ADR in
  `docs/adr/`, same compact one-paragraph format as the existing ones, with a matching
  update to the relevant `docs/spec/decisions/<concept>.md` file. It must be
  `status: Proposed`, not `Accepted` — architecture is Lucas's call, so flag as
  **Blocking** any PR where the `developer` agent marked its own new ADR `Accepted`.
  An ADR it supersedes should say so.
- **Testing seams**: covered by one of the two seams in `docs/spec/testing.md`, or a
  narrow unit test where isolated logic deserves one — not a test reaching into internal
  structure.
- **PR and commit hygiene**: the PR body follows `pr-conventions`; commit messages follow
  `commit-conventions`.
- **No reintroduced references** to the external project this architecture was adapted
  from, or to the private course/platform the underlying concepts were studied from —
  neither should ever be named anywhere in this repository.

## 3. Report

A prioritized list, most important first. For each finding: **Blocking** (violates a
written convention, an ADR, or is a functional bug) or **Nit** (style preference, doesn't
block merge). Say where (file:line) and why, citing the convention it violates.

End with an explicit verdict: **Approved** or **Changes requested**. If nothing is wrong,
say so plainly — don't invent nitpicks to seem thorough.
