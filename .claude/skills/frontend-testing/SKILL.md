---
name: frontend-testing
description: Use when validating Marginalia's React + Vite frontend with the Playwright MCP tools — how to drive the real running app and what "done" looks like for a UI task before approving its pull request.
---

# Frontend testing (Playwright MCP)

Every phase in `docs/ROADMAP.md`, starting with Phase 0's health check, ships a piece of
UI — this is how you validate it before a task's pull request can merge.

## How to drive the app

- Start from `browser_snapshot` (the accessibility tree), not a screenshot, to find and
  reference elements — it's cheaper and more reliable than reading pixels.
- Use `browser_find` for a quick lookup of one element instead of a full snapshot when
  you already know roughly what you're looking for.
- Use `browser_take_screenshot` only when the thing being judged is actually visual
  (layout, spacing, a chart) — not as the default way to "look at" the page.
- Check `browser_console_messages` after the flow for swallowed JS errors that didn't
  surface in the UI.
- Check `browser_network_requests` for failed or slow calls, and specifically for the SSE
  stream (Phase 2 onward) — confirm events arrive in order and the connection closes
  cleanly instead of hanging.
- For a streaming or progressively-rendering flow, use `browser_wait_for` on the expected
  text appearing rather than a fixed delay.
- Close the tab (`browser_tabs` / `browser_close`) when the validation pass is done.

## What to validate

Exercise the specific user-facing flow the task's PR claims to add or change end to end —
not just "does the page load." For example: Knowledge Base manager (Phase 1) means
actually creating a Knowledge Base, uploading a PDF, and seeing it listed with metadata
and the Copyright Guardrail's verdict — not just confirming the form renders.

## Relationship to the two seams

This is a manual-but-scripted validation pass per task, on top of the two seams in
`docs/spec/testing.md` (see `backend-testing` and `worker-testing`) — it doesn't replace them.
Seams run in CI without a browser and cover backend behavior; Playwright confirms the
actual end-user flow works, which only a real browser can show.
