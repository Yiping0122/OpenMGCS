import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { GradePanel } from '../pages/DashboardPage'
import { assessmentJson, evidenceCsv } from './report-export'
import { gradePercent, humanize } from './presentation'
import type { AssessmentResponse, ScenarioResult } from '../types/api'

const result = { scenario_id: 'x', scenario_name: 'Cladding Reuse', profile_version: '1.0.0', ruleset_version: '1', method_name: 'bayesian', method_version: '1', configuration_source: 'demo', executed_at: '', admissibility: { state: 'insufficient_evidence', passed_rules: 0, failed_rules: [], conditions: [], missing_evidence: ['residual_capacity'] }, grade_distribution: null, recommendation: { route: null, route_display_name: null, intervention_level: null, actions: [] }, explanation: { supporting: [], limiting: [], missing_impact: [] }, confidence: { evidence: 'low', model: 'unknown', decision: 'low', composite: 0.1 }, pipeline_steps: [] } satisfies ScenarioResult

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
})

describe('client-side report export', () => {
  it('exports the complete JSON snapshot', () => expect(JSON.parse(assessmentJson(assessment)).persistence).toBe('none'))
  it('exports an evidence CSV', () => {
    const csv = evidenceCsv(assessment)
    expect(csv).toContain('"Surface Damage","5","%"')
    expect(csv).toContain('"Visual Inspection"')
  })
})
