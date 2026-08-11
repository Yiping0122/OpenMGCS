# API Reference

The live, version-matched OpenAPI schema is served at `/openapi.json` with Swagger UI at `/docs`. This document describes usage conventions not captured by endpoint summaries.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Service, decision-core, stateless mode, and version status |
| `GET` | `/features` | Canonical indicator names, units, types, options, and bounds |
| `GET` | `/scenarios` | Active scenario summaries |
| `GET` | `/scenarios/{id}` | Scenario metadata and evidence requirements |
| `GET` | `/strategies` | Registered decision strategies |
| `GET` | `/case-studies` | Case-study summaries |
| `GET` | `/case-studies/{id}` | Frozen benchmark inputs and reproducibly calculated results |
| `POST` | `/assess` | Validate, calculate, audit, and immediately return an assessment |

## Assessment contract

`POST /assess` accepts a component, zero or more evidence records, and at least one unique scenario ID. An evidence record uses exactly one canonical unit from `/features`. Duplicate active evidence records for the same feature and duplicate scenario IDs are rejected with HTTP 422.

Missing evidence should be omitted or represented with `is_missing: true` and `value: null`. Numeric zero is a real observation and is never treated as missing. Reliability and source acceptability are evaluated against each selected scenario.

```json
{
  "component": {
    "component_id": "PCP-0001",
    "assessment_pathway": "ex_situ",
    "original_use": "external_wall"
  },
  "evidence": [
    {
      "feature_id": "residual_capacity",
      "value": 82,
      "unit": "%",
      "source_type": "ndt",
      "reliability_class": "medium"
    }
  ],
  "scenarios": ["internal_loadbearing_wall"]
}
```

Validation failures return 422. Unknown scenarios return 404. The API returns a result per scenario with admissibility, posterior grade distribution (only when grading is permitted), recommendation, explanation, confidence, and pipeline-step audit summaries. There are no assessment-history or report-storage endpoints in v0.5.

## Case-study benchmarks

Case-study endpoints are read-only public parameter sets. Case 01 keeps its five observations fixed while calculating separate scenario-conditioned Bayesian posteriors for U1 and U2 from each scenario's priors and likelihood matrix. These benchmark calculations do not mutate or bypass `/assess`.
