# Architecture

OpenMGCS is a research decision-support demonstrator. It separates evidence collection, deterministic admissibility, probabilistic grading, recommendation, explanation, confidence, and audit recording so each result remains inspectable.

## Application architecture

```mermaid
flowchart LR
  U["Researcher / assessor"] --> UI["React + TypeScript UI"]
  UI -->|"typed JSON / HTTPS"| API["FastAPI application"]
  API --> VALID["Pydantic contracts and indicator validation"]
  VALID --> PIPE["Assessment pipeline"]
  PIPE --> EVID["1. Evidence sufficiency"]
  EVID --> RULES["2. Admissibility rules"]
  RULES --> BAYES["3. Bayesian A–E grading"]
  BAYES --> REC["4. Recommendation"]
  REC --> EXPLAIN["5. Explanation"]
  EXPLAIN --> CONF["6. Confidence"]
  CONF --> AUDIT["7. Audit record"]
  API --> DB[("SQLite assessment store")]
  RULES --> YAML[("Versioned YAML scenarios")]
  BAYES --> PARAMS[("Research-demo priors and likelihoods")]
```

The rule layer is authoritative for admissibility within a selected scenario. Bayesian grading runs only for `admissible` or `conditional` cases. Missing or inadequate evidence yields `insufficient_evidence`; it is not silently converted to a poor grade. The Bayesian posterior is a decision aid and does not override safety-critical or prohibited-condition failures.

## Repository structure

```mermaid
flowchart TD
  ROOT["openmgcs/"] --> FE["frontend/"]
  ROOT --> BE["backend/"]
  ROOT --> DOCS["docs/"]
  ROOT --> GH[".github/workflows/"]
  ROOT --> OPS["Docker Compose + Render blueprint"]
  FE --> PAGES["src/pages — MVP workflows"]
  FE --> COMPONENTS["src/components — layout and UI primitives"]
  FE --> CLIENT["src/lib + src/types — API boundary"]
  BE --> API["mgcs_platform/api — HTTP + persistence"]
  BE --> CORE["mgcs_platform/decision_core — methodology"]
  BE --> PROFILES["decision_profiles — versioned scenarios"]
  BE --> TESTS["tests — core and API behavior"]
  CORE --> STRATEGIES["decision_strategies — Bayesian plugin"]
  CORE --> STAGES["evidence, admissibility, recommendation, explanation, confidence"]
```

## Design constraints

- Scenario thresholds are configurable research-demo defaults, not certification criteria.
- Units are canonical API data (`%`, `min`, `mm`, `W/m²K`), not presentation-only labels.
- Every assessment scenario gets an isolated pipeline instance to prevent audit-state leakage under concurrency.
- SQLite suits the single-instance MVP. Multi-instance deployment requires PostgreSQL and migrations.
- Scenario configuration and Bayesian parameters require provenance, review, and versioning before scientific claims are made.

