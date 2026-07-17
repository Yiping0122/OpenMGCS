export interface ComponentProfile {
  component_id: string
  component_type: string
  assessment_pathway: 'in_situ' | 'ex_situ'
  original_use: string
  age_years?: number
  dimensions?: { width_mm?: number; height_mm?: number; thickness_mm?: number }
  disassembly_condition?: string
  connection_damage?: string
  hazardous_material_status?: string
  documentation_completeness?: string
  service_context?: string
}

export interface EvidenceRecord {
  evidence_id?: string
  feature_id: string
  feature_display_name?: string
  value: number | string | boolean | null
  unit?: string | null
  source_type: string
  reliability_class: string
  notes?: string
  is_missing?: boolean
}

export interface ScenarioInfo {
  id: string
  name: string
  description: string
  version: string
  status: string
  authority_status: string
  required_evidence: string[]
  allowed_interventions: string[]
}

export interface GradeDistribution {
  A: number
  B: number
  C: number
  D: number
  E: number
  most_probable: string | null
}

export interface ScenarioResult {
  scenario_id: string
  scenario_name: string
  admissibility: {
    state: string
    passed_rules: number
    failed_rules: string[]
    conditions: string[]
    missing_evidence: string[]
  }
  grade_distribution: GradeDistribution
  recommendation: {
    route: string | null
    route_display_name: string | null
    intervention_level: string | null
    actions: string[]
  }
  explanation: {
    supporting: string[]
    limiting: string[]
    missing_impact: string[]
  }
  confidence: {
    evidence: string
    model: string
    decision: string
    composite: number | null
  }
  pipeline_steps: { step: string; status: string; time_ms?: number }[]
}

export interface AssessmentResponse {
  assessment_id: string
  component_id: string
  results: Record<string, ScenarioResult>
  status: string
}
