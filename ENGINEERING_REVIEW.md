# OpenMGCS Engineering Review Report

## v0.5.0 final acceptance addendum — 18 July 2026

The public MVP now operates in anonymous, no-permanent-server-storage mode. SQLite persistence and browser `localStorage` history were removed. The current response remains only in per-tab `sessionStorage` for Dashboard and Report rendering. Reports are generated client-side and support browser print/Save as PDF, complete JSON, and evidence CSV downloads.

Dashboard/report semantics now distinguish completed, warning, skipped, and limited pipeline stages; hide A–E probabilities when grading was not performed; render percentages and proportional bars; humanize internal labels; explain confidence; and provide a deterministic “Why this decision?” narrative. System-font fallbacks, Unicode source text, responsive tables, print CSS, and Vercel SPA rewrites address Knowledge Base and direct-route rendering risks. Safari, Chrome, live Vercel, and mobile-device checks remain manual because those environments were not controlled in this review.

## Internal Load-Bearing Wall consistency fix — 11 August 2026

The prohibited condition `PC-0022` described an absolute residual-capacity floor below 50%, but its profile had no trigger value. The engine treated a prohibited condition with no trigger list as triggered whenever its feature existed; therefore every complete Internal Load-Bearing Wall assessment containing residual capacity was returned as inadmissible before mandatory rules ran. The profile now encodes `< 50%` explicitly, the engine ignores malformed trigger-less prohibitions rather than silently firing them, and all hard-gate outcomes are returned as structured rule results. Pipeline invariants reject inadmissible outcomes without a failed hard gate. Backend-provided grading status and skip reasons now drive Dashboard and Report wording.

Review date: 17 July 2026  
Scope: source snapshot supplied in `openmgcs/` (no Git metadata was present)

## Executive assessment

The MVP has a sound conceptual decomposition: evidence sufficiency, deterministic admissibility, pluggable grading, recommendation, explanation, confidence, and audit. The review raised it toward a public scientific-software baseline without redesigning the product. The most important corrections are concurrency isolation, typed API input, canonical unit/range validation, scenario-aware evidence handling, correct mandatory-rule actions, responsive evidence and Knowledge Base layouts, deployment hardening, and documentation/CI.

The repository remains a research demonstrator. The supplied source contains no associated paper or DOI-resolved methodology specification, and the Bayesian priors/likelihoods are labelled research-demo defaults in code. Therefore this review can verify internal consistency with the implemented seven-stage MGCS workflow, but cannot claim independent equivalence to an absent paper. That verification must be completed before a scientific v1.0 release.

## Modifications and rationale

### Decision core and methodology

- Added a canonical indicator catalog with names, units, types, categorical domains, and defensible input bounds. This prevents `%`, `mm`, minutes, and `W/m²K` from becoming ambiguous presentation strings.
- Added model-level evidence validation and canonicalized legacy thermal aliases (`W/m2K`, `W/m^2K`). Invalid units, values, and categorical observations now fail before rule or Bayesian processing.
- Corrected the admissibility engine to honor `failure_action`. Previously every failed mandatory rule became inadmissible, even profiles explicitly declaring `conditional` or `flag_warning`.
- Corrected evidence-sufficiency accounting so inadequate reliability and disallowed inferred/estimated sources increment missing counts and expose an explanatory status.
- Preserved the methodology boundary: prohibited conditions and mandatory admissibility precede Bayesian grading; insufficient/inadmissible cases do not receive a posterior grade.
- Removed unused `numpy` and multipart dependencies. The current implementation uses the standard library for Bayesian calculations and accepts JSON only.

### API and persistence

- Replaced the untyped `dict` assessment body with a Pydantic `AssessmentRequest`. The OpenAPI contract now describes required data and returns consistent 422 validation errors.
- Rejected duplicate active feature records and duplicate scenario IDs, eliminating order-dependent evidence overwrites.
- Added `GET /features` so clients and researchers can inspect the canonical indicator contract.
- Instantiated one pipeline per scenario execution. The previous process-global pipeline mutated `step_records`, creating a race in concurrent requests and possible audit contamination.
- Hardened health reporting so it exposes stateless-mode status and the API version without host filesystem paths.
- Disabled credentialed CORS when wildcard origins are used. Production documentation now requires an exact origin.
- Removed SQLite and all assessment-history endpoints for the v0.5 anonymous, no-permanent-storage model.

### Frontend and UX

- Corrected fire-resistance, carbonation, crack-width, and dimensional-deviation domains and used the canonical `W/m²K` typography.
- Added the crack-width indicator required by scenario rules; previously users could not supply evidence used by the external-wall methodology.
- Removed universal “required” enforcement from the evidence step. Required evidence differs by scenario; blocking users before scenario selection contradicted the backend methodology. The pipeline now reports scenario-specific insufficiency.
- Added finite-number validation and retained zero as a legitimate measured value.
- Improved component ID guidance and normalization, evidence-grid reflow, page gutters, mobile navigation semantics, and narrow-screen heading/action wrapping.
- Fixed Knowledge Base rendering by replacing overflow-prone JSON `<pre>` content with semantic wrapping data, adding horizontal containment to tables, reflowing tabs/cards, and adding an accessible search label.
- Removed the unsupported timber scenario from the Knowledge Base. The backend and component model implement precast concrete panels only.
- Removed obsolete Vite starter CSS and the production source-inspection plugin; renamed the package from `my-app`.

### Docker, Render, GitHub, and CI/CD

- Removed the obsolete Compose schema version and made frontend startup wait for backend health.
- Added explicit local CORS configuration.
- Changed the backend container to a non-root user, omitted tests from the runtime image, added a health check, and enabled trusted proxy-header handling for managed hosting.
- Added a canonical root Render Blueprint with `backend` root directory, health check, pinned Python line, no persistent disk, and externally supplied CORS value.
- Added a repository `.gitignore` covering secrets, databases, caches, environments, build output, and logs.
- Added GitHub Actions jobs for backend tests, frontend lint/build, and Docker Compose builds with read-only default permissions.

### Documentation

- Added architecture, deployment, repository-structure, and roadmap diagrams in Mermaid, keeping them diffable and renderable by GitHub.
- Added dedicated API conventions, deployment constraints, release verification, and a v0.5-to-v3.0 roadmap.
- Updated the root documentation pointers and corrected the distinction between the frontend `/api` proxy path and a direct backend origin.

## Remaining risks and recommendations

1. Obtain the associated paper, citation metadata, and any calibration dataset; create traceability from each rule, prior, likelihood, confidence weight, and recommendation mapping to a paper section or cited source.
2. Add a formal schema and lint command for scenario YAML. Several regulatory statements are dated illustrative defaults and need jurisdiction/version review.
3. Move Bayesian parameters from Python constants to versioned, validated parameter artifacts with calibration metrics and a model card. Naive conditional independence can over-concentrate posteriors.
4. Add API versioning, migrations, immutable assessment revisions, and PostgreSQL before multi-instance deployment.
5. Add frontend component tests and end-to-end accessibility tests. The current CI validates types, lint, build, backend behavior, and container construction but not browser interactions.
6. Add security policy, code of conduct, issue/PR templates, dependency updates, SBOM/container scanning, release signing, and a reproducibility archive before broad public launch.

## Acceptance criteria status

- Existing MVP retained: yes.
- Functional redesign avoided: yes.
- Indicator/form/validation/typography/responsive defects addressed: yes, within implemented component scope.
- Backend/API/Docker reviewed and hardened: yes.
- Architecture, deployment, repository diagrams and roadmap: delivered in `docs/`.
- GitHub/Render/future CI preparation: delivered; live deployment was not performed.
- Full paper equivalence: pending paper availability and traceability review; no unsupported claim is made.
