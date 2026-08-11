export type BenchmarkGrade = 'A' | 'B' | 'C' | 'D' | 'E'

export interface BenchmarkEvidence {
  feature_id: string; name: string; value: number; unit: string
}

export interface BenchmarkScenarioResult {
  scenario_id: 'U1' | 'U2'; name: string; interpretation: string
  priors: Record<BenchmarkGrade, number>
  likelihood_matrix: Record<string, Record<BenchmarkGrade, number>>
  joint_likelihoods: Record<BenchmarkGrade, number>
  evidence: number
  posterior: Record<BenchmarkGrade, number>
  dominant_grade: BenchmarkGrade
  dominant_probability: number
}

export interface CaseStudy {
  case_id: string; title: string; status: string; message: string
  component: { component_id: string; component_type: string; display_name: string; original_use: string; assessment_pathway: 'ex_situ' }
  evidence: Record<string, BenchmarkEvidence>
  grades: BenchmarkGrade[]
  calculated_results: Record<'U1' | 'U2', BenchmarkScenarioResult>
}
