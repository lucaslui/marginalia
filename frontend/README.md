# Frontend

React + Vite SPA, no BFF: it calls the FastAPI backend directly at `VITE_API_URL`
(default `http://localhost:8000`), with CORS open on the API side for local development.

## Running locally

```bash
npm install
npm run dev     # http://localhost:5173, needs the backend running (see ../backend/README.md)
npm run build   # type-checks (tsc -b) and builds
npm run lint
```
