import type { AssessmentResponse } from '../types/api'
import { humanize } from './presentation'

const csvCell = (value: unknown) => `"${String(value ?? '').replace(/"/g, '""')}"`

export function assessmentJson(assessment: AssessmentResponse): string {
  return JSON.stringify(assessment, null, 2)
}

export function evidenceCsv(assessment: AssessmentResponse): string {
  const header = ['Feature', 'Value', 'Unit', 'Source', 'Reliability', 'Missing', 'Notes']
  const rows = assessment.evidence.map(item => [
    item.feature_display_name || humanize(item.feature_id), item.value, item.unit,
    humanize(item.source_type), humanize(item.reliability_class), item.is_missing ? 'Yes' : 'No', item.notes,
  ])
  return [header, ...rows].map(row => row.map(csvCell).join(',')).join('\r\n')
}

export function downloadText(content: string, filename: string, type: string): void {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const anchor = document.createElement('a')
  anchor.href = url; anchor.download = filename; anchor.click(); URL.revokeObjectURL(url)
}
