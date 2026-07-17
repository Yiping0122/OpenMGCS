"""
OpenMGCS API — FastAPI Backend (V3)

RESTful endpoints for the decision core with SQLite persistence.
"""

import json
import os
import sqlite3
import sys
import uuid
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from mgcs_platform.decision_core.feature_catalog import FEATURE_CATALOG
from mgcs_platform.decision_core.models import AssessmentRequest
from mgcs_platform.decision_core.pipeline import AssessmentPipeline
from mgcs_platform.decision_core.scenario_loader import ScenarioLoader

@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="OpenMGCS API",
    description="Open-source MGCS Reuse Decision Platform",
    version="3.0.0",
    lifespan=lifespan,
)

# CORS: configurable origins via env var, defaults to localhost + all for dev
_CORS_RAW = os.environ.get("CORS_ALLOWED_ORIGINS", "*")
if _CORS_RAW == "*":
    _CORS_ORIGINS = ["*"]
else:
    _CORS_ORIGINS = [o.strip() for o in _CORS_RAW.split(",") if o.strip()]
    # Always allow localhost for development
    for _lh in ["http://localhost", "http://localhost:3000", "http://localhost:5173", "http://localhost:8000"]:
        if _lh not in _CORS_ORIGINS:
            _CORS_ORIGINS.append(_lh)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_CORS_ORIGINS,
    allow_credentials=_CORS_ORIGINS != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Data directory ──
DATA_DIR = Path(os.environ.get("OPENMGCS_DATA_DIR", "./data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "openmgcs.db"

scenario_loader = ScenarioLoader()


# ── SQLite Setup ──
def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS assessments (
                id TEXT PRIMARY KEY,
                component_id TEXT NOT NULL,
                component_json TEXT NOT NULL,
                evidence_json TEXT NOT NULL,
                scenarios_json TEXT NOT NULL,
                results_json TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS assessment_results (
                id TEXT PRIMARY KEY,
                assessment_id TEXT NOT NULL,
                scenario_id TEXT NOT NULL,
                admissibility_state TEXT,
                grade_distribution_json TEXT,
                recommendation_json TEXT,
                confidence_json TEXT,
                explanation_json TEXT,
                pipeline_steps_json TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (assessment_id) REFERENCES assessments(id)
            )
        """)
        conn.commit()


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


# ── Routes ──

@app.get("/")
async def root():
    return {"name": "OpenMGCS API", "version": "3.0.0", "status": "operational"}


@app.get("/health")
async def health():
    try:
        with get_db() as conn:
            conn.execute("SELECT 1").fetchone()
        database_status = "connected"
    except sqlite3.Error:
        database_status = "unavailable"
    return {
        "status": "healthy" if database_status == "connected" else "degraded",
        "decision_core": "loaded",
        "database": database_status,
        "version": app.version,
    }


@app.get("/scenarios")
async def list_scenarios():
    try:
        scenarios = scenario_loader.load_all()
        return {"scenarios": [{"id": s.scenario_id, "name": s.scenario_display_name,
                               "description": s.scenario_description, "version": s.metadata.version,
                               "status": s.metadata.status, "authority_status": s.metadata.authority_status,
                               "required_evidence": [r.feature_id for r in s.required_evidence],
                               "allowed_interventions": [i.value for i in s.allowed_intervention_levels]}
                              for s in scenarios.values()]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/scenarios/{scenario_id}")
async def get_scenario(scenario_id: str):
    try:
        scenario = scenario_loader.load_scenario(scenario_id)
        return {"id": scenario.scenario_id, "name": scenario.scenario_display_name,
                "description": scenario.scenario_description,
                "metadata": json.loads(scenario.metadata.model_dump_json()),
                "mandatory_rules_count": len(scenario.mandatory_rules),
                "conditional_rules_count": len(scenario.conditional_rules),
                "required_evidence": [r.feature_id for r in scenario.required_evidence]}
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/strategies")
async def list_strategies():
    from mgcs_platform.decision_core.decision_strategies.registry import StrategyRegistry
    return {"strategies": StrategyRegistry.list_strategies()}


@app.get("/features")
async def list_features():
    """Return the canonical indicator names, units, domains and input bounds."""
    return {"features": [{"id": feature_id, **definition} for feature_id, definition in FEATURE_CATALOG.items()]}


@app.post("/assess")
async def run_assessment(request: AssessmentRequest):
    """Run a complete MGCS assessment with persistence."""
    try:
        assessment_id = request.assessment_id or f"A-{str(uuid.uuid4())[:8].upper()}"
        component = request.component
        evidence = request.evidence
        scenario_ids = request.scenarios

        # Save to database
        try:
            with get_db() as conn:
                conn.execute("""
                    INSERT INTO assessments (id, component_id, component_json, evidence_json, scenarios_json, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (assessment_id, component.component_id,
                      component.model_dump_json(),
                      json.dumps([json.loads(e.model_dump_json()) for e in evidence]),
                      json.dumps(scenario_ids), "running",
                      datetime.now(timezone.utc).isoformat()))
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise HTTPException(status_code=409, detail=f"Assessment {assessment_id} already exists") from exc

        # Run assessment
        results = {}
        for sid in scenario_ids:
            scenario = scenario_loader.load_scenario(sid)
            # The pipeline owns mutable audit state, so each scenario run receives
            # its own instance. This also makes concurrent API requests isolated.
            result = AssessmentPipeline().run(assessment_id, component, evidence, scenario)
            results[sid] = {
                "scenario_id": result.scenario_id,
                "scenario_name": result.scenario_display_name,
                "admissibility": {
                    "state": result.admissibility.state.value,
                    "passed_rules": len(result.admissibility.passed_rules),
                    "failed_rules": result.admissibility.failed_rules,
                    "conditions": result.admissibility.conditions,
                    "missing_evidence": result.admissibility.missing_evidence,
                },
                "grade_distribution": {
                    "A": result.decision_output.grade_distribution.A if result.decision_output.grade_distribution else 0,
                    "B": result.decision_output.grade_distribution.B if result.decision_output.grade_distribution else 0,
                    "C": result.decision_output.grade_distribution.C if result.decision_output.grade_distribution else 0,
                    "D": result.decision_output.grade_distribution.D if result.decision_output.grade_distribution else 0,
                    "E": result.decision_output.grade_distribution.E if result.decision_output.grade_distribution else 0,
                    "most_probable": result.decision_output.grade_distribution.most_probable_grade.value if result.decision_output.grade_distribution and result.decision_output.grade_distribution.most_probable_grade else None,
                },
                "recommendation": {
                    "route": result.recommendation.route if result.recommendation else None,
                    "route_display_name": result.recommendation.route_display_name if result.recommendation else None,
                    "intervention_level": result.recommendation.intervention_level.value if result.recommendation and result.recommendation.intervention_level else None,
                    "actions": result.recommendation.actions if result.recommendation else [],
                },
                "explanation": {
                    "supporting": result.explanation.supporting_factors if result.explanation else [],
                    "limiting": result.explanation.limiting_factors if result.explanation else [],
                    "missing_impact": result.explanation.missing_evidence_impact if result.explanation else [],
                },
                "confidence": {
                    "evidence": result.confidence.evidence.value,
                    "model": result.confidence.model.value,
                    "decision": result.confidence.decision.value,
                    "composite": result.confidence.composite_index,
                },
                "pipeline_steps": [{"step": s.step_name.value, "status": s.status, "time_ms": s.execution_time_ms} for s in result.pipeline_steps],
            }

            # Save result
            with get_db() as conn:
                conn.execute("""
                    INSERT INTO assessment_results (id, assessment_id, scenario_id, admissibility_state,
                        grade_distribution_json, recommendation_json, confidence_json, explanation_json,
                        pipeline_steps_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (f"{assessment_id}-{sid}", assessment_id, sid,
                      result.admissibility.state.value,
                      json.dumps(results[sid]["grade_distribution"]),
                      json.dumps(results[sid]["recommendation"]),
                      json.dumps(results[sid]["confidence"]),
                      json.dumps(results[sid]["explanation"]),
                      json.dumps(results[sid]["pipeline_steps"]),
                      datetime.now(timezone.utc).isoformat()))
                conn.commit()

        # Mark complete
        with get_db() as conn:
            conn.execute("""
                UPDATE assessments SET status = ?, results_json = ?, completed_at = ? WHERE id = ?
            """, ("completed", json.dumps(results), datetime.now(timezone.utc).isoformat(), assessment_id))
            conn.commit()

        return {"assessment_id": assessment_id, "component_id": component.component_id,
                "results": results, "status": "completed"}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/assessments")
async def list_assessments():
    """List all saved assessments."""
    with get_db() as conn:
        rows = conn.execute("SELECT id, component_id, status, created_at, completed_at FROM assessments ORDER BY created_at DESC").fetchall()
        return {"assessments": [{"id": r["id"], "component_id": r["component_id"],
                                  "status": r["status"], "created_at": r["created_at"],
                                  "completed_at": r["completed_at"]} for r in rows]}


@app.get("/assessments/{assessment_id}")
async def get_assessment(assessment_id: str):
    """Get a specific assessment result."""
    with get_db() as conn:
        row = conn.execute("SELECT * FROM assessments WHERE id = ?", (assessment_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Assessment not found")
        return {"id": row["id"], "component_id": row["component_id"],
                "status": row["status"], "results": json.loads(row["results_json"] or "{}"),
                "created_at": row["created_at"], "completed_at": row["completed_at"]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
