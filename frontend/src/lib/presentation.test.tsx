import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { GradePanel } from '../pages/DashboardPage'
import { assessmentJson, evidenceCsv } from './report-export'
import { gradePercent, gradingSkipMessage, humanize, whyThisDecision } from './presentation'
import type { AssessmentResponse, ScenarioResult } from '../types/api'

const result = { scenario_id: 'x', scenario_name: 'Cladding Reuse', profile_version: '1.0.0', ruleset_version: '1', method_name: 'bayesian', method_version: '1', configuration_source: 'demo', executed_at: '', admissibility: { state: 'insufficient_evidence', passed_rules: 0, failed_rules: [], failed_mandatory_rules: [], mandatory_rule_results: [], conditions: [], missing_evidence: ['residual_capacity'] }, grading_status: 'skipped', grading_skip_reason: 'missing_mandatory_evidence', decision_state_basis: 'missing_mandatory_evidence', grade_distribution: null, recommendation: { route: null, route_display_name: null, intervention_level: null, actions: [] }, explanation: { supporting: [], limiting: [], missing_impact: [] }, confidence: { evidence: 'low', model: 'unknown', decision: 'low', composite: 0.1 }, pipeline_steps: [] } satisfies ScenarioResult

const assessment = { assessment_id: 'A-1', component_id: 'PCP-0001', component: { component_id: 'PCP-0001', component_type: 'precast_concrete_wall_panel', assessment_pathway: 'ex_situ', original_use: 'external_wall' }, evidence: [{ feature_id: 'surface_damage', feature_display_name: 'Surface Damage', value: 5, unit: '%', source_type: 'visual_inspection', reliability_class: 'medium', notes: 'checked' }], selected_scenarios: ['x'], results: { x: result }, generated_at: '', software_version: '0.5.0', status: 'completed', persistence: 'none' } satisfies AssessmentResponse

describe('presentation semantics', () => {
  it('humanizes enums and formats grade percentages', () => {
    expect(humanize('insufficient_evidence')).toBe('Insufficient Evidence')
    expect(humanize('residual_capacity')).toBe('Residual Load-Bearing Capacity')
    expect(gradePercent(0.76)).toBe('76%')
  })
  it('hides grade bars when grading was skipped', () => {
    const html = renderToStaticMarkup(<GradePanel result={result} />)
    expect(html).toContain('Grade estimation was not performed')
    expect(html).not.toContain('Grade A')
  })
  it('uses backend skip reason and failed rule for an inadmissible decision', () => {
    const failedRule = { rule_id: 'R-1', rule_name: 'Hazardous Material Status', feature: 'hazardous_material_status', actual_value: 'detected', unit: null, operator: '==', threshold_or_required_value: 'not_detected', passed: false, result: 'failed' as const, criticality: 'safety_critical', message: 'Hazardous materials were detected.' }
    const inadmissible = { ...result, admissibility: { ...result.admissibility, state: 'inadmissible', missing_evidence: [], failed_rules: ['R-1'], failed_mandatory_rules: [failedRule], mandatory_rule_results: [failedRule] }, grading_skip_reason: 'mandatory_rule_failure' as const }
    expect(gradingSkipMessage(inadmissible)).toContain('mandatory admissibility requirements')
    expect(gradingSkipMessage(inadmissible)).not.toContain('evidence is missing')
    expect(whyThisDecision(inadmissible)).toContain('Hazardous materials were detected')
    const exported = JSON.parse(assessmentJson({ ...assessment, results: { x: inadmissible } }))
    expect(exported.results.x.grading_skip_reason).toBe('mandatory_rule_failure')
    expect(exported.results.x.admissibility.failed_mandatory_rules[0].rule_id).toBe('R-1')
  })
})

describe('client-side report export', () => {
  it('exports the complete JSON snapshot', () => expect(JSON.parse(assessmentJson(assessment)).persistence).toBe('none'))
  it('exports an evidence CSV', () => {
    const csv = evidenceCsv(assessment)
    expect(csv).toContain('"Surface Damage","5","%"')
    expect(csv).toContain('"Visual Inspection"')
  })
})
