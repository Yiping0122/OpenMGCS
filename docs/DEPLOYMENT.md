# Deployment Guide

## Deployment topology

```mermaid
flowchart TB
  DEV["Developer"] -->|"push / pull request"| GH["GitHub repository"]
  GH --> CI["GitHub Actions: tests, lint, build, containers"]
  GH -->|"manual deploy after CI"| RENDER["Render web service"]
  GH -->|"frontend deploy"| STATIC["Static host: Render / Vercel / Netlify"]
  USER["Browser"] -->|"HTTPS"| STATIC
  STATIC -->|"HTTPS API requests"| RENDER
  RENDER --> APP["Uvicorn + FastAPI, one service instance"]
  APP --> DISK[("Persistent disk /var/data")]
  APP --> CONFIG["Bundled versioned scenario YAML"]
```

## Local Docker deployment

Copy `.env.example` to `.env`, then run `docker compose up --build`. The UI is at `http://localhost`, the API at `http://localhost:8000`, and OpenAPI at `http://localhost:8000/docs`. Compose waits for the backend health check before starting the frontend proxy.

## Render backend

The root `render.yaml` is the canonical Blueprint. Create a Blueprint from the GitHub repository and set `CORS_ALLOWED_ORIGINS` to the exact HTTPS frontend origin. The included persistent disk stores SQLite at `/var/data/openmgcs.db`.

Do not use `*` for production CORS. Keep one running API instance while SQLite is used. Render disk storage is attached to one instance and is not a horizontally scalable database.

## Frontend

Build from `frontend/` with `npm ci && npm run build`; publish `frontend/dist`. Set `VITE_API_URL` at build time to the backend origin, without a trailing slash (for example, `https://openmgcs-api.onrender.com`). For Docker Compose, the default `/api` is proxied by nginx.

## Release verification

1. Confirm CI passes and scenario profile changes were reviewed.
2. Verify `/health`, `/docs`, `/features`, and `/scenarios`.
3. Submit known admissible, conditional, inadmissible, and insufficient-evidence fixtures.
4. Confirm the displayed indicator units match `/features`.
5. Confirm the audit pipeline has seven ordered steps.
6. Back up the persistent disk before schema-affecting releases.

## Production evolution

Before horizontal scaling, move persistence to PostgreSQL, introduce Alembic migrations, create immutable assessment revisions, add authentication/authorization, and publish calibrated/model-card evidence for Bayesian parameters.

