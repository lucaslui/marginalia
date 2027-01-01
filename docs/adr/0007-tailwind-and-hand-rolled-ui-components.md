---
status: Accepted
date: 2026-12-30
---

# Tailwind CSS v4 and a hand-rolled `components/ui/` folder, not a component-library dependency

The frontend built in Phase 1's first two tasks used plain hand-written CSS with no
design system, which doesn't scale to the pages Phases 2–6 still need to ship. The
decision is Tailwind CSS v4 (via `@tailwindcss/vite`, no `tailwind.config.js` needed)
for styling, plus a small hand-rolled `frontend/src/components/ui/` folder of plain
React components styled with Tailwind utility classes — not a dependency on shadcn/ui,
Radix, or any other npm component-kit. This keeps the only new runtime dependencies to
Tailwind itself and `lucide-react` for icons, both free with no required paid tier
(consistent with the project's cost principle), gives full control over a small,
deliberately-scoped component set (`Button`, `Input`, `Checkbox`, `Card`, `Badge`,
`Dialog`, `EmptyState`, `Spinner`, `Brand`) instead of fighting a heavier library's
opinions later, and reads as one of the simpler ways to add a reusable design layer to a
Vite + React app. Colors and other design values are semantic CSS custom properties
(`--canvas`, `--ink`, `--accent`, status tones, etc., redefined per
`prefers-color-scheme`) exposed to Tailwind via `@theme inline`, so components reach for
`bg-canvas`/`text-ink` rather than a raw Tailwind color utility — the consequence is one
more layer to keep in sync (token names in `index.css` vs. usage in components) in
exchange for light/dark mode and any future palette change staying a one-file edit
instead of a project-wide find-and-replace.
