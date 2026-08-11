import type { ScenarioResult } from '../types/api'

const LABELS: Record<string, string> = {
  residual_capacity: 'Residual Load-Bearing Capacity',
  hazardous_material_status: 'Hazardous Material Status',
  dimensional_tolerance: 'Dimensional Tolerance',
  insufficient_evidence: 'Insufficient Evidence',
  completed_with_warning: 'Completed with Warning',
}

export function humanize(value: string): string {
  return LABELS[value] || value.split('_').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ')
}

export function gradePercent(value: number): string {
  return `${Math.round(value * 100)}%`
}

export function gradingSkipMessage(result: ScenarioResult): string {
  if (result.grading_skip_reason === 'missing_mandatory_evidence') return 'Grade estimation was not performed because mandatory evidence is missing.'
  if (result.grading_skip_reason === 'mandatory_rule_failure') return `Grade estimation was not performed because one or more mandatory admissibility requirements were not satisfied for ${result.scenario_name} reuse.`
  return 'Grade estimation was not performed because an explicit admissibility gate prevented grading.'
}

export function whyThisDecision(result: ScenarioResult): string {
  const state = result.admissibility.state
  const opening = state === 'admissible'
    ? `The component satisfies the mandatory requirements for ${result.scenario_name}.`
    : state === 'conditional'
      ? `The component is conditionally admissible for ${result.scenario_name}.`
      : state === 'insufficient_evidence'
        ? 'The decision is deferred because mandatory evidence is missing or does not meet the required reliability.'
        : `The component does not satisfy the mandatory requirements for ${result.scenario_name}.`
  const failed = result.admissibility.failed_mandatory_rules
  if (result.admissibility.state === 'inadmissible' && failed.length) {
    const primary = failed[0].message || `${failed[0].rule_name} was not satisfied.`
    const remaining = failed.length > 1 ? ` ${failed.length - 1} additional mandatory requirement${failed.length > 2 ? 's were' : ' was'} not satisfied.` : ''
    const support = result.explanation.supporting[0] ? ` Supporting evidence such as ${humanize(result.explanation.supporting[0])} satisfies a relevant threshold, but the failed mandatory requirement prevents this reuse scenario.` : ''
    return `The component is inadmissible for ${result.scenario_name} reuse because ${primary}${remaining}${support}`
  }
  const grade = result.grade_distribution?.most_probable
    ? ` Grade ${result.grade_distribution.most_probable} is most probable based on the available evidence.` : ''
  const support = result.explanation.supporting[0] ? ` Strongest support: ${humanize(result.explanation.supporting[0])}.` : ''
  const limit = result.explanation.limiting[0] ? ` Principal limitation: ${humanize(result.explanation.limiting[0])}.` : ''
  const intervention = result.recommendation.intervention_level
    ? ` The ${humanize(result.recommendation.intervention_level).toLowerCase()} intervention level reflects the recommended actions.` : ''
  const missing = result.admissibility.missing_evidence.length
    ? ` Additional evidence required: ${result.admissibility.missing_evidence.map(humanize).join(', ')}.` : ''
  return `${opening}${grade}${support}${limit}${intervention}${missing}`
}

export function confidenceExplanation(result: ScenarioResult): string {
  if (!result.grade_distribution) return 'Composite confidence is low because mandatory evidence is missing or grading was not permitted; probabilistic grading was not performed.'
  const margin = Math.round(result.grade_distribution.probability_margin * 100)
  return `Composite confidence combines evidence completeness and reliability (40%), model separation (30%), and decision clarity (30%). The current dominant-grade margin is ${margin} percentage points. Scores are indicative research-demo measures, not calibrated certification probabilities.`
}
