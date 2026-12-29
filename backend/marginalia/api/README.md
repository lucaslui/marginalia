# api

Minimal REST surface in FastAPI, no domain logic. Right now it's just `GET /health`,
which reports whether Postgres and Qdrant actually respond (not just whether the process
is up) — the Phase 0 proof that backend, infra and frontend are wired together. CORS
origins come from `ORIGINS_ALLOWED`. Routes for real features land here phase by phase,
each as its own router module included from `create_app`.
