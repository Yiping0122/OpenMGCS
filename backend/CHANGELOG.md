# Changelog

All notable changes to the OpenMGCS project.

## [0.5.0] — 2026-07-18

### Added
- Case 01 scenario-sensitive Bayesian benchmark with frozen U1/U2 parameters, API endpoints, comparison UI, technical expansion and assessment prefill
- Public frontend deployment placeholder and deployed backend endpoints
- Anonymous no-permanent-server-storage assessment mode
- Print-optimised current-session report with browser Save as PDF
- Complete assessment JSON and evidence-summary CSV downloads
- Human-readable Dashboard state and evidence labels
- Percentage grade distribution, proportional bars, dominant grade and probability margin
- Deterministic “Why this decision?” summaries and confidence explanations
- Warning, skipped and limited pipeline status semantics
- System-font typography, Unicode checks and Vercel SPA route rewrite

### Removed
- SQLite assessment/result persistence and assessment-history API endpoints
- Browser `localStorage` report history

### Fixed
- Internal Load-Bearing Wall absolute-floor condition now explicitly evaluates residual capacity `< 50%` instead of firing for every observed value
- Inadmissible results now require and expose structured failed mandatory/prohibited rules
- Grading skip reasons distinguish missing evidence from mandatory-rule failure

## [3.0.0] — 2025-07

### Added
- React web frontend (6 pages: Home, Assessment, Dashboard, Report, Knowledge Base, About)
- FastAPI backend with SQLite persistence and full REST API
- Docker Compose deployment support
- Open source project documentation (LICENSE, CONTRIBUTING, ROADMAP, CITATION.cff)

### Changed
- Platform name: MGCS → OpenMGCS
- Backend data directory default: ./data (Docker-compatible)

## [2.0.0] — 2025-07

### Added
- Plugin-based decision strategy architecture (`decision_strategies/`)
- `AssessmentPipeline` with 7 auditable steps (Evidence → Rules → Strategy → Recommendation → Explanation → Confidence → Audit)
- `StrategyRegistry` for automatic strategy discovery
- V2 `EvidenceRecord` as first-class object with full metadata (ID, Inspector, Attachments, Verification)
- `DecisionOutput` decoupled from Bayesian internals (strategy-agnostic)
- `AssessmentResult` combining all pipeline outputs
- FastAPI backend with `/assess`, `/scenarios`, `/strategies` endpoints

### Changed
- Package structure: `mgcs_core/` → `mgcs_platform/decision_core/`
- Models upgraded from V1 to V2 (schema_version 2.0.0)
- `AssessmentRunner` → `AssessmentPipeline` (step-based architecture)
- Recommendation engine now operates on `DecisionOutput` (not Bayesian directly)
- Evidence model supports: images, PDFs, IFC, digital passports

### Removed
- Streamlit frontend (migrated to React)
- `mgcs_core/` package (merged into `mgcs_platform/`)

## [1.0.0] — 2025-07

### Added
- Initial Streamlit MVP with 6-page wizard
- Bayesian A–E grading engine
- Rule-based admissibility screening
- 4 YAML decision profiles (external wall, load-bearing, non-load-bearing, cladding)
- Scenario-aware probabilistic grading
- JSON Schema definitions (7 schemas)
- 16 unit tests
