# Frontend

React + Vite SPA, no BFF: it calls the FastAPI backend directly at `VITE_API_URL`
(default `http://localhost:8000`), with CORS open on the API side for local development.

## Running locally

```bash
npm install
npm run dev     # http://localhost:3000, needs the backend running (see ../backend/README.md)
npm run build   # type-checks (tsc -b) and builds
npm run lint
```

## Styling

Tailwind CSS v4 (`@tailwindcss/vite`, no `tailwind.config.js`) plus a small hand-rolled
`src/components/ui/` folder of plain React components — no component-library dependency
(see [ADR 0007](../docs/adr/0007-tailwind-and-hand-rolled-ui-components.md)). Design
tokens are semantic CSS custom properties in `src/index.css` (`--canvas`, `--ink`,
`--accent`, status tones, etc., redefined under `@media (prefers-color-scheme: dark)`
and exposed to Tailwind via `@theme inline`) — reach for `bg-canvas`/`text-ink`-style
classes in components, never a raw Tailwind color.
