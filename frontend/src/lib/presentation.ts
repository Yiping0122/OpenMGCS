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

export function whyThisDecision(result: ScenarioResult): string {
  const state = result.admissibility.state
  const opening = state === 'admissible'
    ? `The component satisfies the mandatory requirements for ${result.scenario_name}.`
    : state === 'conditional'
      ? `The component is conditionally admissible for ${result.scenario_name}.`
      : state === 'insufficient_evidence'
        ? 'The decision is deferred because mandatory evidence is missing or does not meet the required reliability.'
        : `The component does not satisfy the mandatory requirements for ${result.scenario_name}.`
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
