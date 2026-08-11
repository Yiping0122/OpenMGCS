# OpenMGCS

OpenMGCS is an open-source research demonstrator for evidence-aware, explainable, and auditable reuse assessment of precast concrete wall panels using the Multi-Level Grading and Classification System (MGCS).

> The bundled thresholds, Bayesian priors, and likelihoods are illustrative research defaults. OpenMGCS is not a certification tool. Verify every result against project requirements, current regulations, and qualified engineering judgement.

## What the MVP does

- Collects component and traceable evidence records.
- Evaluates four versioned YAML reuse scenarios.
- Separates evidence sufficiency and admissibility from Bayesian A–E grading.
- Produces recommendations, explanations, confidence, and a seven-stage audit record.
- Returns an anonymous assessment result without permanent server-side storage.

## Case Studies

Case 01, **Scenario-Sensitive Reuse Grading of a Precast Concrete Wall Panel**, demonstrates that identical measured evidence can produce different probabilistic classifications under different target-use contexts. Its frozen priors and likelihood matrices are stored as a reproducible validated benchmark; the application calculates joint likelihoods, evidence terms, and posterior distributions rather than storing final percentages as the result.

The authoritative matrix-derived evidence terms are `P(F|U1) = 0.01146744` and `P(F|U2) = 0.103054`. Displayed joint likelihoods and percentages may be rounded, but benchmark calculations retain the original matrix precision.

Case 01 is explanatory and does not replace the main assessment workflow or its versioned decision profiles.

## Public deployment

- Frontend: `<VERCEL_PRODUCTION_URL — insert after confirming the production project>`
- Backend: `https://openmgcs.onrender.com`
- API documentation: `https://openmgcs.onrender.com/docs`
- Health: `https://openmgcs.onrender.com/health`

The Render free service may sleep after inactivity; the first request can take approximately one minute.

OpenMGCS v0.5 is an anonymous research demonstrator. Assessment inputs and reports are not permanently stored on the OpenMGCS server. The current result is held in browser `sessionStorage`; download or print the report before leaving the session.

## Quick start

### Docker Compose

```bash
docker compose up --build
```

Open the UI at `http://localhost`, the API at `http://localhost:8000`, and Swagger UI at `http://localhost:8000/docs`.

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest httpx
uvicorn mgcs_platform.api.main:app --reload
```

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

The Vite UI runs at `http://localhost:5173`. Set `VITE_API_URL=http://localhost:8000` in `frontend/.env` when it is not behind the Docker nginx proxy.

## Quality checks

```bash
cd backend && pytest -q
cd frontend && npm run lint && npm run build
docker compose build
```

The same checks run in GitHub Actions. Generated caches, databases, secrets, environments, and build output are ignored by Git.

## Documentation

- [Architecture and repository structure](docs/architecture.md)
- [Deployment guide and deployment diagram](docs/deployment.md)
- [Data privacy and persistence](docs/data-privacy-and-persistence.md)
- [API conventions](docs/API.md)
- [Development roadmap, v0.5 → v3.0](docs/ROADMAP.md)
- [Detailed engineering review](ENGINEERING_REVIEW.md)
- [Contributing guide](backend/CONTRIBUTING.md)

## API summary

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Service health and stateless-mode status |
| `GET` | `/features` | Canonical indicator contract |
| `GET` | `/scenarios` | Scenario summaries |
| `GET` | `/scenarios/{id}` | Scenario detail |
| `GET` | `/strategies` | Registered strategies |
| `GET` | `/case-studies` | Available reproducible benchmarks |
| `GET` | `/case-studies/{id}` | Frozen parameters and calculated benchmark results |
| `POST` | `/assess` | Calculate and immediately return an assessment |

## Configuration

| Variable | Used by | Default | Production guidance |
| --- | --- | --- | --- |
| `VITE_API_URL` | frontend build | `/api` | Exact backend origin, no trailing slash |
| `CORS_ALLOWED_ORIGINS` | backend | `*` | Exact comma-separated HTTPS origins |
| `PORT` | backend host | `8000` | Supplied by the platform |

## Deployment

The root `render.yaml` deploys the stateless backend from `backend/`. Configure `CORS_ALLOWED_ORIGINS`, then deploy the frontend with `VITE_API_URL=https://openmgcs.onrender.com`.

## Project status

The source currently labels itself as a v0.5 public MVP while internal schemas and API metadata have independent technical versions. Future releases should unify product, schema, strategy, scenario, and API version policies. See the roadmap and review report for the v1.0 scientific-assurance gates.

## License and citation

MIT licensed. Citation metadata is in [CITATION.cff](backend/CITATION.cff). Replace placeholder project authorship and paper metadata with the associated publication details before the first archival release.
