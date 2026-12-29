---
name: commit-conventions
description: Use before writing any git commit message in the Marginalia repository — subject and body format so history reads consistently across tasks.
---

# Commit conventions

[Conventional Commits v1.0.0](https://www.conventionalcommits.org/en/v1.0.0/). Commits
before this convention was adopted don't follow it — don't rewrite history to match,
just apply it going forward.

## Subject line

```
<type>[optional scope]: <description>
```

- **type** — one of: `feat` (a user-facing capability), `fix` (a bug fix), `docs`
  (`docs/`, ADRs, any `CLAUDE.md`, READMEs), `refactor` (restructures code without
  changing behavior), `test` (adds/changes tests only), `perf` (performance
  improvement), `chore` (dependencies, config, build/tooling), `ci` (`.github/workflows`).
  Pick the type that best describes the *dominant* change — see Granularity below for
  keeping a commit to one dominant change in the first place.
- **scope** — optional, parenthesized, lowercase. Use the domain-concept module name
  when a commit is scoped to one (`graph`, `rag`, `ingestion`, `memory`, `guardrails`,
  `router`, `actions`, `queue`, `api`, `observability`, `evals`, `core` — see root
  `CLAUDE.md`'s module breakdown), or `frontend` for frontend-only work. Omit it for a
  cross-cutting change (process docs, root `CLAUDE.md`, CI) rather than forcing one.
- **description** — imperative mood ("add", not "added"/"adds"), lowercase after the
  colon, no trailing period, the whole subject line ideally under ~72 characters.
- **Breaking change**: `!` right after the type/scope (`feat(api)!: ...`) and/or a
  `BREAKING CHANGE:` footer explaining the break. Rare pre-v1, but still correct usage
  if one happens.

## Body

Add one only when the subject alone doesn't carry the reasoning. One blank line after
the subject, then one to a few short paragraphs explaining *why*, not a restatement of
the diff — whoever reads it can already see the diff. Good triggers for a body: a
non-obvious tradeoff, a decision that could look wrong without context, a change that
touches several files for one reason.

## Granularity

One commit per coherent change. Don't bundle an unrelated fix into a feature commit, and
don't split one coherent change into commits that don't each stand on their own.

## Footer(s)

One or more `token: value` (or `token #value`) lines after the body, each its own line,
no blank line between them. `BREAKING CHANGE: <explanation>` goes first if present.
Every commit always ends with this footer:

```
Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
```

## Examples

```
feat(ingestion): add PDF upload with copyright confirmation

Records the confirmation timestamp before ingestion starts, per
ADR 0003 — the Researcher owns that judgment, not the system.

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
```

```
fix(api): return 404 instead of 500 on a missing Knowledge Base id

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
```

```
docs: accept ADR 0005 (SQLAlchemy + Alembic)

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
```

## What never belongs in a commit message

Per the project's own confidentiality rules: no mention of the external project this
architecture was adapted from, and no mention of the private course/platform the
underlying concepts were studied from. Neither should ever be named anywhere in this
repository, commit history included.
