export interface ComponentProfile {
  component_id: string
  component_type: string
  assessment_pathway: 'in_situ' | 'ex_situ'
  original_use: string
  age_years?: number
  dimensions?: { width_mm?: number; height_mm?: number; thickness_mm?: number }
  [key: string]: unknown
}

export interface EvidenceRecord {
  evidence_id?: string
  feature_id: string
  feature_display_name?: string
  value: number | string | boolean | null
  unit?: string | null
  source_type: string
  reliability_class: string
  notes?: string | null
  is_missing?: boolean
}

export interface ScenarioInfo {
  id: string; name: string; description: string; version: string; status: string
  authority_status: string; required_evidence: string[]; allowed_interventions: string[]
}

export interface GradeDistribution {
  A: number; B: number; C: number; D: number; E: number
  most_probable: string | null
  probability_margin: number
}

export interface RuleResult {
  rule_id: string; rule_name: string; feature: string; actual_value: number | string | boolean | null
  unit: string | null; operator: string; threshold_or_required_value: number | string | boolean | unknown[]
  passed: boolean; result: 'passed' | 'failed' | 'conditional' | 'insufficient_evidence'
  criticality: string | null; message: string | null
}

export interface ScenarioResult {
  scenario_id: string; scenario_name: string; profile_version: string; ruleset_version: string
  method_name: string; method_version: string; configuration_source: string; executed_at: string
  admissibility: { state: string; passed_rules: number; failed_rules: string[]; failed_mandatory_rules: RuleResult[]; mandatory_rule_results: RuleResult[]; conditions: string[]; missing_evidence: string[] }
  grading_status: 'completed' | 'skipped'
  grading_skip_reason: 'missing_mandatory_evidence' | 'mandatory_rule_failure' | 'explicit_admissibility_gate' | null
  decision_state_basis: 'all_mandatory_rules_passed' | 'conditional_intervention_required' | 'mandatory_rule_failure' | 'missing_mandatory_evidence'
  grade_distribution: GradeDistribution | null
  recommendation: { route: string | null; route_display_name: string | null; intervention_level: string | null; actions: string[] }
  explanation: { supporting: string[]; limiting: string[]; missing_impact: string[] }
  confidence: { evidence: string; model: string; decision: string; composite: number | null }
  pipeline_steps: { step: string; status: string; time_ms?: number | null }[]
}

export interface AssessmentResponse {
  assessment_id: string; component_id: string; component: ComponentProfile; evidence: EvidenceRecord[]
  selected_scenarios: string[]; results: Record<string, ScenarioResult>; generated_at: string
  software_version: string; status: string; persistence: 'none'
}
