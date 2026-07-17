# OpenMGCS — Open-source MGCS Reuse Decision Platform

> Evidence-aware, scenario-aware and explainable platform for evaluating whether end-of-life building components can be reused.

**V2.0.0 — Plugin-based Architecture with FastAPI Backend**

---

## What's New in V2

V2 is a complete architectural refactor from the Streamlit MVP (V1):

| V1 (MVP) | V2 (Current) |
|----------|-------------|
| Streamlit frontend | **FastAPI backend** (React frontend ready) |
| Hard-coded Bayesian | **Plugin-based decision strategies** |
| Simple evidence dict | **First-class Evidence object** with full metadata |
| Recommendation coupled to Bayesian | **Strategy-agnostic Recommendation** |
| Monolithic runner | **Pipeline with auditable steps** |
| `mgcs_core` package | **`mgcs_platform` with modular architecture** |

### Architecture

```
Browser
   │
   ▼
┌─────────────────────────────────┐
│  React / Next.js (future)       │
│  or Streamlit (dev UI)          │
└─────────────────────────────────┘
   │
   ▼ HTTP/REST
┌─────────────────────────────────┐
│  FastAPI Backend                │
│  /assess  /scenarios  /health   │
└─────────────────────────────────┘
   │
   ▼
┌─────────────────────────────────┐
│  Assessment Pipeline            │
│  1. Evidence Validation         │
│  2. Rule Checking               │
│  3. Decision Strategy (plugin)  │
│  4. Recommendation              │
│  5. Explanation                 │
│  6. Confidence                  │
│  7. Audit Log                   │
└─────────────────────────────────┘
   │
   ▼
┌─────────────────────────────────┐
│  Decision Strategy Plugins      │
│  ✅ Bayesian (V1 default)       │
│  ⏳ Adaptive MCDM               │
│  ⏳ Knowledge Graph             │
│  ⏳ Random Forest               │
│  ⏳ LLM Reasoner                │
└─────────────────────────────────┘
   │
   ▼
┌─────────────────────────────────┐
│  Configuration Layer            │
│  YAML Decision Profiles         │
│  JSON Schema                    │
│  Scenario Library               │
└─────────────────────────────────┘
```

---

## Quick Start

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
git clone https://github.com/your-org/openmgcs.git
cd openmgcs
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Run FastAPI Backend

```bash
uvicorn mgcs_platform.api.main:app --reload --host 0.0.0.0 --port 8000
```

API docs at: http://localhost:8000/docs

### Run Tests

```bash
# V2 Pipeline tests (18 tests)
pytest tests/test_v2_pipeline.py -v

# V1 Legacy tests (16 tests)
pytest tests/test_decision_core.py -v
```

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | API info |
| GET | `/health` | Health check |
| GET | `/scenarios` | List all scenarios |
| GET | `/scenarios/{id}` | Get scenario details |
| GET | `/strategies` | List decision strategies |
| POST | `/assess` | Run assessment |

### Example API Request

```bash
curl -X POST http://localhost:8000/assess \
  -H "Content-Type: application/json" \
  -d '{
    "assessment_id": "A-0001",
    "component": {
      "component_id": "PCP-0001",
      "component_type": "precast_concrete_wall_panel",
      "assessment_pathway": "ex_situ",
      "original_use": "external_wall",
      "age_years": 25,
      "disassembly_condition": "good",
      "connection_damage": "minor",
      "hazardous_material_status": "not_detected"
    },
    "evidence": [
      {"feature_id": "residual_capacity", "value": 82, "unit": "%", "source_type": "laboratory_test", "reliability_class": "high"},
      {"feature_id": "fire_resistance", "value": 110, "unit": "min", "source_type": "certificate", "reliability_class": "high"},
      {"feature_id": "surface_damage", "value": 12, "unit": "%", "source_type": "visual_inspection", "reliability_class": "medium"}
    ],
    "scenarios": ["internal_non_loadbearing_wall"]
  }'
```

---

## Project Structure

```
openmgcs/
├── mgcs_platform/                          # Main Python package
│   ├── __init__.py
│   ├── decision_core/                      # Decision intelligence layer
│   │   ├── __init__.py
│   │   ├── models.py                       # V2 canonical data models
│   │   ├── pipeline.py                     # 7-step assessment pipeline
│   │   ├── scenario_loader.py              # YAML scenario loader
│   │   ├── decision_strategies/            # Plugin-based strategies
│   │   │   ├── __init__.py
│   │   │   ├── base.py                     # Abstract strategy interface
│   │   │   ├── bayesian.py                 # Bayesian (V1 default)
│   │   │   └── registry.py                 # Strategy discovery
│   │   ├── admissibility/                  # Rule-based admissibility
│   │   │   ├── __init__.py
│   │   │   └── engine.py
│   │   ├── recommendation/                 # Route mapping
│   │   │   ├── __init__.py
│   │   │   └── engine.py
│   │   ├── explanation/                    # Explanation generation
│   │   │   ├── __init__.py
│   │   │   └── engine.py
│   │   ├── confidence/                     # Confidence calculation
│   │   │   ├── __init__.py
│   │   │   └── calculator.py
│   │   ├── evidence/                       # Evidence validation
│   │   │   ├── __init__.py
│   │   │   └── checker.py
│   │   └── audit/                          # Audit logging (future)
│   │       └── __init__.py
│   ├── api/                                # FastAPI backend
│   │   ├── __init__.py
│   │   ├── main.py                         # FastAPI app
│   │   ├── routes/                         # API routes (future)
│   │   └── schemas/                        # API schemas (future)
│   └── frontend/                           # React frontend (future)
├── decision_profiles/                      # YAML scenario configs
│   ├── scenario_same_use_external_wall.yaml
│   ├── scenario_internal_loadbearing_wall.yaml
│   ├── scenario_internal_non_loadbearing_wall.yaml
│   ├── scenario_cladding.yaml
│   └── scenario_library.yaml
├── tests/
│   ├── test_v2_pipeline.py                 # V2 tests (18 tests)
│   └── test_decision_core.py               # V1 legacy tests
├── requirements.txt
└── README.md
```

---

## Decision Pipeline (7 Steps)

Every assessment goes through 7 independently recordable steps:

| Step | Name | Records |
|------|------|---------|
| 1 | Evidence Validation | Completeness, missing items |
| 2 | Rule Checking | Admissibility state, rule traces |
| 3 | Decision Strategy | Grade distribution (plugin-agnostic) |
| 4 | Recommendation | Reuse route, intervention level |
| 5 | Explanation | Supporting/limiting factors, counterfactuals |
| 6 | Confidence | Evidence/model/decision confidence |
| 7 | Audit Log | Full pipeline record, configuration hash |

---

## Evidence Object (V2 Upgrade)

Evidence is now a first-class object capable of accommodating future data types:

```python
class EvidenceRecord:
    # Core
    evidence_id: str           # Auto-generated UUID
    feature_id: str
    value: float | str | bool

    # Source & Provenance
    source_type: EvidenceSource           # visual_inspection, laboratory_test, etc.
    source_reference: str                 # Certificate number, report ID
    inspector_id: str                     # Who collected it
    inspector_organization: str
    inspector_qualification: str

    # Reliability & Confidence
    reliability_class: ReliabilityClass   # high, medium, low
    confidence_score: float               # 0-1
    uncertainty: Uncertainty

    # Temporal
    observed_at: str           # When the observation was made
    recorded_at: datetime      # When it was entered
    valid_until: str           # Evidence expiration

    # Attachments (future-proof)
    attachments: List[EvidenceAttachment]  # images, PDFs, IFC files

    # Extended Metadata
    metadata: EvidenceMetadata
        inspection_method: str
        equipment_used: str
        standard_reference: str
        laboratory_name: str
        laboratory_accreditation: str

    # Verification
    is_verified: bool
    verified_by: str
    verified_at: str
```

---

## Decision Strategy Plugin Interface

All strategies implement the same interface:

```python
class DecisionStrategy(ABC):
    @property
    @abstractmethod
    def strategy_id(self) -> str

    @abstractmethod
    def evaluate(self, component, evidence, scenario, admissibility) -> DecisionOutput
```

To add a new strategy:

1. Create `decision_strategies/your_strategy.py`
2. Implement `DecisionStrategy` interface
3. Register: `StrategyRegistry.register(YourStrategy)`

The Pipeline automatically discovers and uses registered strategies.

---

## Target Technology Stack (V3+)

| Layer | Technology |
|-------|-----------|
| Frontend | React, Next.js, TypeScript, Tailwind CSS, shadcn/ui |
| Backend | FastAPI, Python, Pydantic |
| Database | SQLite (V2) → PostgreSQL (V3) |
| Decision Core | Python (plugin-based) |
| Deployment | GitHub → Vercel (frontend) + Render/Railway (backend) |

---

## Research Demo Notice

> All scenario thresholds are labelled `authority_status: research_demo`.
> Verify all outputs against project-specific requirements and local regulations.

---

## Citation

```bibtex
@software{openmgcs_2025,
  title = {OpenMGCS: Open-source MGCS Reuse Decision Platform},
  year = {2025},
  url = {https://github.com/your-org/openmgcs},
  note = {V2.0.0 — Plugin-based architecture}
}
```

## License

MIT License
