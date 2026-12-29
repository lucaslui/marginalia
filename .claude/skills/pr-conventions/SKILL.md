---
name: pr-conventions
description: Use when opening or updating a pull request for a Marginalia task branch (task/<short-slug> into main) — the required title and body structure so the reviewer and tester agents, and the user, can evaluate it consistently.
---

# Pull request conventions

One pull request per task, from `task/<short-slug>` into `main`. Never merge it
yourself — it waits for the `reviewer` agent's code approval and the `tester` agent's
behavior approval (see root `CLAUDE.md`'s "Development workflow").

## Title

Same register as a commit subject (see the `commit-conventions` skill): imperative mood,
no period, states what the task does — not the branch name, not a ticket id.

## Body

In this order, omitting a section only when it's genuinely not applicable (say so rather
than deleting it silently):

1. **Summary** — one to three bullets: what changed and why. Don't restate the diff line
   by line; the diff is right there.
2. **Traces to** — a link to the `docs/spec/user-stories.md` story or `docs/ROADMAP.md`
   phase this implements. If it's a pure refactor or chore with no story/phase, say that
   explicitly instead of inventing one.
3. **Backend / Frontend** — confirm both shipped together for a user-facing feature, per
   `docs/ROADMAP.md`'s "every phase ships backend and frontend together." If this task is
   deliberately backend-only (the matching frontend task is tracked separately), say so
   and why.
4. **ADRs** — link any new or changed ADR, or write "none."
5. **Test plan** — which of the two seams in `docs/spec/testing.md` were exercised, and anything
   the `tester` agent should specifically re-check locally (a command to run, a page and
   flow to click through). Include a screenshot or short clip for a UI change.

## Scope

Keep a PR to one task. If it grows into two unrelated changes while you're in there,
split it into two branches and two PRs rather than bundling them.
