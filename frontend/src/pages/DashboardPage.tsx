import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import type { AssessmentResponse, ScenarioResult } from '../types/api'
import { confidenceExplanation, gradePercent, gradingSkipMessage, humanize, whyThisDecision } from '../lib/presentation'

const GRADES = ['A', 'B', 'C', 'D', 'E'] as const
const GRADE_DESCRIPTIONS: Record<string, string> = { A: 'Highest reuse potential', B: 'Good reuse potential', C: 'Conditional reuse potential', D: 'Limited reuse potential', E: 'Not suitable for the assessed reuse' }

function readAssessment(): AssessmentResponse | null {
  try { return JSON.parse(sessionStorage.getItem('lastAssessment') || 'null') } catch { return null }
}

export function GradePanel({ result }: { result: ScenarioResult }) {
  const distribution = result.grade_distribution
  if (result.grading_status === 'skipped' || !distribution) return <p className="rounded-lg bg-amber-50 p-4 text-sm text-amber-900">{gradingSkipMessage(result)}</p>
  const ranked = GRADES.map(grade => ({ grade, value: distribution[grade] })).sort((a, b) => b.value - a.value)
  return <div className="space-y-3">
    <div><p className="font-semibold">Dominant Grade: {distribution.most_probable}</p><p className="text-sm text-slate-600">{GRADE_DESCRIPTIONS[distribution.most_probable || '']}</p><p className="text-xs text-slate-500">Probability margin: {gradePercent(distribution.probability_margin)}</p></div>
    <div className="space-y-2" aria-label="Grade probability distribution">
      {ranked.map(({ grade, value }) => <div key={grade}>
        <div className="flex justify-between text-sm"><span>Grade {grade}</span><span>{gradePercent(value)}</span></div>
        <div className="h-3 overflow-hidden rounded bg-slate-200"><div className="h-full bg-slate-700 print:bg-black" style={{ width: gradePercent(value) }} /></div>
      </div>)}
    </div>
  </div>
}

export default function DashboardPage() {
  const [assessment] = useState(readAssessment)
  const [selectedScenario, setSelectedScenario] = useState(() => assessment ? Object.keys(assessment.results)[0] : '')
  if (!assessment) return <div className="mx-auto max-w-4xl py-20 text-center"><h2 className="text-xl font-bold">No Assessment Results</h2><p className="mb-6 text-slate-500">Run an assessment to see decision results here.</p><Button onClick={() => location.href = '/assessment'}>Start New Assessment</Button></div>
  const result = assessment.results[selectedScenario]
  const deferred = result.admissibility.state === 'insufficient_evidence'
  return <div className="mx-auto max-w-6xl space-y-6">
    <header className="flex flex-wrap items-start justify-between gap-3"><div><h1 className="text-2xl font-bold">Decision Dashboard</h1><p className="text-sm text-slate-500">Assessment ID: {assessment.assessment_id}</p></div><div className="flex gap-2"><Button variant="outline" onClick={() => location.href = '/report'}>View Report</Button><Button onClick={() => location.href = '/assessment'}>New Assessment</Button></div></header>
    <div className="flex flex-wrap gap-2">{Object.entries(assessment.results).map(([id, item]) => <button key={id} onClick={() => setSelectedScenario(id)} className={`rounded-lg border px-4 py-2 text-sm ${id === selectedScenario ? 'border-blue-600 bg-blue-50' : 'bg-white'}`}>{item.scenario_name} <Badge variant="outline">{humanize(item.admissibility.state)}</Badge></button>)}</div>
    <Card><CardContent className="pt-6"><h2 className="text-lg font-semibold">{deferred ? 'Assessment completed — decision deferred because mandatory evidence is missing.' : `${humanize(result.admissibility.state)} for ${result.scenario_name}`}</h2></CardContent></Card>
    <div className="grid gap-4 md:grid-cols-2">
      <Card><CardHeader><CardTitle>Grade Distribution</CardTitle></CardHeader><CardContent><GradePanel result={result} /></CardContent></Card>
      <Card><CardHeader><CardTitle>Recommendation</CardTitle></CardHeader><CardContent className="space-y-3"><p className="font-semibold">{result.recommendation.route_display_name || 'Decision deferred'}</p><p className="text-sm">Intervention level: {humanize(result.recommendation.intervention_level || 'not_applicable')}</p><ul className="list-disc pl-5 text-sm">{result.recommendation.actions.map(action => <li key={action}>{humanize(action)}</li>)}</ul></CardContent></Card>
    </div>
    <Card><CardHeader><CardTitle>Why this decision?</CardTitle></CardHeader><CardContent><p className="text-sm leading-6">{whyThisDecision(result)}</p></CardContent></Card>
    <div className="grid gap-4 md:grid-cols-2">
      <Card><CardHeader><CardTitle>Confidence</CardTitle></CardHeader><CardContent className="space-y-2 text-sm"><dl className="grid grid-cols-2 gap-2"><dt>Evidence confidence</dt><dd>{humanize(result.confidence.evidence)}</dd><dt>Model confidence</dt><dd>{humanize(result.confidence.model)}</dd><dt>Decision confidence</dt><dd>{humanize(result.confidence.decision)}</dd><dt>Composite score</dt><dd>{result.confidence.composite == null ? 'Not available' : `${Math.round(result.confidence.composite * 100)}% (indicative)`}</dd></dl><details className="rounded bg-slate-50 p-3"><summary className="cursor-pointer font-medium">How confidence is constructed</summary><p className="mt-2">{confidenceExplanation(result)}</p></details></CardContent></Card>
      <Card><CardHeader><CardTitle>Pipeline Execution</CardTitle></CardHeader><CardContent><ul className="space-y-2">{result.pipeline_steps.map(step => <li key={step.step} className="flex justify-between gap-3 text-sm"><span>{humanize(step.step)}</span><Badge variant={step.status === 'completed' ? 'default' : 'outline'}>{humanize(step.status)}</Badge></li>)}</ul></CardContent></Card>
    </div>
    <div className="grid gap-4 md:grid-cols-3">{[['Supporting Evidence', result.explanation.supporting], ['Limiting Evidence', result.admissibility.failed_mandatory_rules.length ? result.admissibility.failed_mandatory_rules.map(rule => rule.message || rule.rule_name) : result.explanation.limiting], ['Missing Evidence', result.admissibility.missing_evidence]].map(([title, items]) => <Card key={title as string}><CardHeader><CardTitle>{title as string}</CardTitle></CardHeader><CardContent><ul className="list-disc pl-5 text-sm">{(items as string[]).length ? (items as string[]).map(item => <li key={item}>{humanize(item)}</li>) : <li className="list-none text-slate-500">None</li>}</ul></CardContent></Card>)}</div>
  </div>
}
