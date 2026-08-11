import type { CaseStudy } from '../types/case-study'

export function createAssessmentPrefill(caseStudy: CaseStudy, scenarioId: 'U1' | 'U2') {
  return {
    benchmark_case_id: caseStudy.case_id,
    benchmark_scenario_id: scenarioId,
    notice: 'Benchmark case loaded — user edits will create a modified simulation.',
    component: {
      component_id: caseStudy.component.component_id,
      assessment_pathway: caseStudy.component.assessment_pathway,
      original_use: caseStudy.component.original_use,
      age_years: 0,
    },
    evidence: Object.values(caseStudy.evidence).map(item => ({
      feature_id: item.feature_id,
      value: item.value,
      unit: item.unit,
      source_type: 'unknown',
      reliability_class: 'unknown',
      notes: `Frozen ${caseStudy.case_id} measured value; source metadata not specified by benchmark.`,
      is_missing: false,
    })),
  }
}
