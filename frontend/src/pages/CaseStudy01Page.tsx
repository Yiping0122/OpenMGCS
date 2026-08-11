import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { api } from '../lib/api'
import { createAssessmentPrefill } from '../lib/case-study'
import type { BenchmarkGrade, BenchmarkScenarioResult, CaseStudy } from '../types/case-study'

const GRADES: BenchmarkGrade[] = ['A', 'B', 'C', 'D', 'E']
const percent = (value: number) => `${(value * 100).toFixed(1)}%`
const jointLikelihood = (value: number) => value.toFixed(value < 0.001 ? 5 : 4)

function ScenarioPanel({ result }: { result: BenchmarkScenarioResult }) {
  return <Card className="min-w-0" data-testid="scenario-result" aria-live="polite">
    <CardHeader><p className="text-xs font-semibold uppercase text-blue-700">{result.scenario_id}</p><CardTitle>{result.name}</CardTitle><p className="text-sm text-slate-600">{result.interpretation}</p></CardHeader>
    <CardContent className="space-y-4"><div className="rounded-lg bg-slate-900 p-4 text-white"><p className="text-xs uppercase tracking-wide">Dominant classification</p><p className="mt-1 text-2xl font-bold">Grade {result.dominant_grade} — {percent(result.dominant_probability)}</p></div>
      <div className="space-y-2" aria-label={`${result.name} posterior distribution`}>{GRADES.map(grade => <div key={grade}><div className="flex justify-between text-sm"><span>Grade {grade}</span><span>{percent(result.posterior[grade])}</span></div><div className="h-3 overflow-hidden rounded bg-slate-200"><div className="h-full bg-blue-700" style={{ width: `${result.posterior[grade] * 100}%` }} /></div></div>)}</div>
    </CardContent>
  </Card>
}

export default function CaseStudy01Page() {
  const navigate = useNavigate()
  const [caseStudy, setCaseStudy] = useState<CaseStudy | null>(null)
  const [selected, setSelected] = useState<'U1' | 'U2'>('U1')
  const [error, setError] = useState('')
  useEffect(() => { api.caseStudy('CASE-01').then(setCaseStudy).catch(error => setError(error instanceof Error ? error.message : 'Unable to load benchmark')) }, [])
  if (error) return <p className="rounded bg-red-50 p-4 text-red-800">{error}</p>
  if (!caseStudy) return <p className="text-sm text-slate-500">Loading validated benchmark…</p>
  const active = caseStudy.calculated_results[selected]
  const scenarioInterpretation = selected === 'U1'
    ? 'The stricter commercial exterior-wall requirements favour Grade B.'
    : 'The more permissive warehouse interior-wall requirements shift the dominant classification to Grade C.'
  const loadCase = () => { sessionStorage.setItem('assessmentPrefill', JSON.stringify(createAssessmentPrefill(caseStudy, selected))); navigate('/assessment') }
  return <div className="mx-auto max-w-6xl space-y-6">
    <header><div className="mb-2 flex flex-wrap gap-2"><Badge>Validated Benchmark</Badge><Badge variant="outline">Frozen Parameters</Badge><Badge variant="outline">Scenario-Specific Bayesian Model</Badge></div><h1 className="text-3xl font-bold">Scenario-Sensitive Reuse Grading</h1><p className="mt-2 text-lg text-slate-600">How target reuse changes the classification of the same recovered component.</p><p className="mt-3 font-medium text-blue-800">Same component. Same observed evidence. Different reuse context. Different probabilistic classification.</p></header>
    <Card><CardHeader><CardTitle>{caseStudy.component.display_name}</CardTitle></CardHeader><CardContent><div className="grid gap-2 text-sm sm:grid-cols-2 lg:grid-cols-5">{Object.entries(caseStudy.evidence).map(([id, item]) => <div key={id} className="rounded-lg bg-slate-50 p-3"><p className="text-xs text-slate-500">{item.name}</p><p className="mt-1 font-semibold">{item.value} {item.unit}</p></div>)}</div><p className="mt-4 rounded border border-emerald-200 bg-emerald-50 p-3 text-sm font-medium text-emerald-900">Evidence remains unchanged between scenarios.</p></CardContent></Card>
    <section><h2 className="mb-3 text-xl font-bold">Compare Target Uses</h2><div className="mb-4 grid gap-2 sm:grid-cols-2" role="group" aria-label="Select target reuse scenario">{(['U1','U2'] as const).map(id => <Button className="h-auto min-h-10 w-full whitespace-normal py-2 text-left sm:text-center" key={id} variant={selected === id ? 'default' : 'outline'} onClick={() => setSelected(id)} aria-pressed={selected === id}>{id} — {caseStudy.calculated_results[id].name}</Button>)}</div><ScenarioPanel result={active} /><p className="mt-3 rounded-lg border border-blue-100 bg-blue-50 p-3 text-sm text-blue-950" data-testid="scenario-interpretation">{scenarioInterpretation}</p></section>
    <Card><CardHeader><CardTitle>What changed?</CardTitle></CardHeader><CardContent className="grid gap-4 text-sm sm:grid-cols-2"><div><h3 className="font-semibold uppercase tracking-wide text-blue-800">Changed</h3><ul className="mt-2 list-disc space-y-1 pl-5"><li>Target reuse scenario: {active.name}</li><li>Scenario-specific priors</li><li>Scenario-specific likelihood/admissibility parameters</li></ul></div><div><h3 className="font-semibold uppercase tracking-wide text-emerald-800">Unchanged</h3><ul className="mt-2 list-disc space-y-1 pl-5"><li>Recovered precast concrete panel</li><li>Measured evidence F1–F5</li><li>Bayesian inference procedure</li><li>A–E grading framework</li></ul></div></CardContent></Card>
    <Card><CardContent className="space-y-3 pt-6 text-sm leading-6"><p>The grade is not a permanent quality label attached to the component. It is a scenario-conditioned probabilistic classification describing how the observed evidence aligns with a particular target reuse context.</p><p>A more permissive scenario does not necessarily produce a numerically higher grade. The posterior distribution depends jointly on scenario-specific priors and feature likelihoods.</p></CardContent></Card>
    <details className="rounded-xl border bg-white p-5"><summary className="cursor-pointer font-semibold">How was this calculated?</summary><div className="mt-5 space-y-5"><div><h3 className="font-semibold">1. Scenario priors</h3><p className="text-sm">{GRADES.map(grade => `${grade}: ${active.priors[grade]}`).join(' · ')}</p></div><div><h3 className="font-semibold">2. Likelihood matrix</h3><div className="mt-2 overflow-x-auto"><table className="min-w-[560px] text-sm"><thead><tr><th className="p-2 text-left">Feature</th>{GRADES.map(grade => <th key={grade} className="p-2">{grade}</th>)}</tr></thead><tbody>{Object.entries(active.likelihood_matrix).map(([feature, values]) => <tr key={feature} className="border-t"><th className="p-2 text-left">{feature} — {caseStudy.evidence[feature].name}</th>{GRADES.map(grade => <td key={grade} className="p-2 text-center">{values[grade]}</td>)}</tr>)}</tbody></table></div></div><div><h3 className="font-semibold">3. Joint likelihoods</h3><p className="break-words text-sm">{GRADES.map(grade => `${grade}: ${jointLikelihood(active.joint_likelihoods[grade])}`).join(' · ')}</p></div><div><h3 className="font-semibold">4. Evidence term</h3><p className="text-sm">P(F|{selected}) = {active.evidence.toPrecision(8)}</p></div><div><h3 className="font-semibold">5. Posterior distribution</h3><p className="text-sm">{GRADES.map(grade => `${grade}: ${percent(active.posterior[grade])}`).join(' · ')}</p></div></div></details>
    <Card><CardContent className="flex flex-col gap-3 pt-6 sm:flex-row sm:items-center sm:justify-between"><div><p className="font-semibold">Explore this evidence in the assessment form</p><p className="text-sm text-slate-600">Selected benchmark context: {selected} — {active.name}</p></div><Button onClick={loadCase}>Load Case into Assessment</Button></CardContent></Card>
  </div>
}
