---
name: commit-conventions
description: Use before writing any git commit message in the Marginalia repository — subject and body format so history reads consistently across tasks.
---

# Commit conventions

Matches the style already in this repository's history (`git log`) — don't introduce a
new convention (e.g. Conventional Commits prefixes) that isn't already in use.

## Subject line

- Imperative mood: "Add", "Fix", "Remove", "Rewrite" — not "Added", "Adds", "Adding".
- Capitalized, no trailing period, ideally under ~60 characters.
- States what changed, plainly — not the task name or branch name.

## Body

Add one only when the subject alone doesn't carry the reasoning. One blank line after
the subject, then one to a few short paragraphs explaining *why*, not a restatement of
the diff — whoever reads it can already see the diff. Good triggers for a body: a
non-obvious tradeoff, a decision that could look wrong without context, a change that
touches several files for one reason.

## Granularity

One commit per coherent change. Don't bundle an unrelated fix into a feature commit, and
don't split one coherent change into commits that don't each stand on their own.

## Trailer

Every commit ends with:

```
Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>
```

## What never belongs in a commit message

Per the project's own confidentiality rules: no mention of the external project this
architecture was adapted from, and no mention of the private course/platform the
underlying concepts were studied from. Neither should ever be named anywhere in this
repository, commit history included.
