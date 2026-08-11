"""OpenMGCS v0.5 stateless FastAPI application."""

import json
import os
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from mgcs_platform.decision_core.feature_catalog import FEATURE_CATALOG
from mgcs_platform.decision_core.case_studies import load_case_study
from mgcs_platform.decision_core.models import AssessmentRequest
from mgcs_platform.decision_core.pipeline import AssessmentPipeline
from mgcs_platform.decision_core.scenario_loader import ScenarioLoader

SOFTWARE_VERSION = "0.5.0"

app = FastAPI(
    title="OpenMGCS API",
    description="Anonymous, stateless MGCS reuse decision research demonstrator",
    version=SOFTWARE_VERSION,
)

_cors_raw = os.environ.get("CORS_ALLOWED_ORIGINS", "*")
_cors_origins = ["*"] if _cors_raw == "*" else [item.strip() for item in _cors_raw.split(",") if item.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_cors_origins != ["*"],
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

scenario_loader = ScenarioLoader()


def init_db() -> None:
    """Backward-compatible no-op: v0.5 intentionally has no database."""


@app.get("/")
async def root():
    return {"name": "OpenMGCS API", "version": SOFTWARE_VERSION, "status": "operational", "persistence": "none"}


@app.get("/health")
async def health():
    return {"status": "healthy", "decision_core": "loaded", "persistence": "none", "version": SOFTWARE_VERSION}


@app.get("/features")
async def list_features():
    return {"features": [{"id": feature_id, **definition} for feature_id, definition in FEATURE_CATALOG.items()]}


@app.get("/scenarios")
async def list_scenarios():
    scenarios = scenario_loader.load_all()
    return {"scenarios": [{
        "id": scenario.scenario_id,
        "name": scenario.scenario_display_name,
        "description": scenario.scenario_description,
        "version": scenario.metadata.version,
        "status": scenario.metadata.status,
        "authority_status": scenario.metadata.authority_status,
        "required_evidence": [item.feature_id for item in scenario.required_evidence],
        "allowed_interventions": [item.value for item in scenario.allowed_intervention_levels],
    } for scenario in scenarios.values()]}


@app.get("/scenarios/{scenario_id}")
async def get_scenario(scenario_id: str):
    try:
        scenario = scenario_loader.load_scenario(scenario_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found") from exc
    return {
        "id": scenario.scenario_id,
        "name": scenario.scenario_display_name,
        "description": scenario.scenario_description,
        "metadata": json.loads(scenario.metadata.model_dump_json()),
        "mandatory_rules_count": len(scenario.mandatory_rules),
        "conditional_rules_count": len(scenario.conditional_rules),
        "required_evidence": [item.feature_id for item in scenario.required_evidence],
    }


@app.get("/strategies")
async def list_strategies():
    from mgcs_platform.decision_core.decision_strategies.registry import StrategyRegistry
    return {"strategies": StrategyRegistry.list_strategies()}


@app.get("/case-studies")
async def list_case_studies():
    case = load_case_study("CASE-01")
    return {"case_studies": [{"case_id": case["case_id"], "title": case["title"], "status": case["status"], "message": case["message"]}]}


@app.get("/case-studies/{case_id}")
async def get_case_study(case_id: str):
    try:
        return load_case_study(case_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/assess")
async def run_assessment(request: AssessmentRequest):
    """Calculate and return an assessment without retaining the payload or result."""
    assessment_id = request.assessment_id or f"A-{str(uuid.uuid4())[:8].upper()}"
    generated_at = datetime.now(timezone.utc).isoformat()
    results = {}

    for scenario_id in request.scenarios:
        try:
            scenario = scenario_loader.load_scenario(scenario_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=f"Scenario {scenario_id} not found") from exc
        result = AssessmentPipeline().run(assessment_id, request.component, request.evidence, scenario)
        distribution = result.decision_output.grade_distribution
        rule_results = [{
            "rule_id": trace.rule_id,
            "rule_name": trace.rule_name or trace.feature_id.replace("_", " ").title(),
            "feature": trace.feature_id,
            "actual_value": trace.observed_value,
            "unit": trace.unit,
            "operator": trace.operator,
            "threshold_or_required_value": trace.threshold,
            "passed": trace.result == "passed",
            "result": trace.result,
            "criticality": trace.criticality,
            "message": trace.message,
        } for trace in result.admissibility.rule_traces]
        gate_rule_ids = {rule.rule_id for rule in scenario.mandatory_rules} | {condition.condition_id for condition in scenario.prohibited_conditions}
        mandatory_rule_results = [item for item in rule_results if item["rule_id"] in gate_rule_ids]
        failed_mandatory_rules = [item for item in mandatory_rule_results if item["result"] == "failed" and item["rule_id"] in result.admissibility.failed_rules]
        if distribution is not None:
            grading_status = "completed"
            grading_skip_reason = None
        elif result.admissibility.state.value == "insufficient_evidence":
            grading_status = "skipped"
            grading_skip_reason = "missing_mandatory_evidence"
        elif result.admissibility.state.value == "inadmissible":
            grading_status = "skipped"
            grading_skip_reason = "mandatory_rule_failure"
        else:
            grading_status = "skipped"
            grading_skip_reason = "explicit_admissibility_gate"
        state_basis = {
            "admissible": "all_mandatory_rules_passed",
            "conditional": "conditional_intervention_required",
            "inadmissible": "mandatory_rule_failure",
            "insufficient_evidence": "missing_mandatory_evidence",
        }[result.admissibility.state.value]
        results[scenario_id] = {
            "scenario_id": result.scenario_id,
            "scenario_name": result.scenario_display_name,
            "profile_version": scenario.metadata.version,
            "ruleset_version": result.audit.ruleset_version,
            "method_name": result.audit.strategy_id,
            "method_version": result.audit.strategy_version,
            "configuration_source": "Research-demo default; configurable illustrative thresholds; MGCS methodology",
            "admissibility": {
                "state": result.admissibility.state.value,
                "passed_rules": len(result.admissibility.passed_rules),
                "failed_rules": result.admissibility.failed_rules,
                "failed_mandatory_rules": failed_mandatory_rules,
                "mandatory_rule_results": mandatory_rule_results,
                "conditions": result.admissibility.conditions,
                "missing_evidence": result.admissibility.missing_evidence,
            },
            "grading_status": grading_status,
            "grading_skip_reason": grading_skip_reason,
            "decision_state_basis": state_basis,
            "grade_distribution": None if distribution is None else {
                "A": distribution.A, "B": distribution.B, "C": distribution.C,
                "D": distribution.D, "E": distribution.E,
                "most_probable": distribution.most_probable_grade.value if distribution.most_probable_grade else None,
                "probability_margin": distribution.probability_margin,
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
            "pipeline_steps": [{"step": step.step_name.value, "status": step.status, "time_ms": step.execution_time_ms} for step in result.pipeline_steps],
            "executed_at": result.generated_at,
        }

    return {
        "assessment_id": assessment_id,
        "component_id": request.component.component_id,
        "component": json.loads(request.component.model_dump_json()),
        "evidence": [json.loads(item.model_dump_json()) for item in request.evidence],
        "selected_scenarios": request.scenarios,
        "results": results,
        "generated_at": generated_at,
        "software_version": SOFTWARE_VERSION,
        "status": "completed",
        "persistence": "none",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
