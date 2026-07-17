import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import type { AssessmentResponse, ScenarioResult } from '../types/api'

const GRADE_COLORS: Record<string, string> = {
  A: 'bg-emerald-500',
  B: 'bg-lime-500',
  C: 'bg-amber-500',
  D: 'bg-orange-500',
  E: 'bg-red-500',
}

const GRADE_LABELS: Record<string, string> = {
  A: 'Grade A — Highest',
  B: 'Grade B — Good',
  C: 'Grade C — Conditional',
  D: 'Grade D — Limited',
  E: 'Grade E — Not Reusable',
}

const ROUTE_COLORS: Record<string, string> = {
  direct_reuse: 'bg-emerald-600',
  repair_reuse: 'bg-blue-600',
  remanufacture: 'bg-amber-600',
  recycle: 'bg-orange-600',
  disposal: 'bg-red-600',
}

export default function DashboardPage() {
  const [assessment, setAssessment] = useState<AssessmentResponse | null>(null)
  const [selectedScenario, setSelectedScenario] = useState<string | null>(null)

  useEffect(() => {
    const raw = sessionStorage.getItem('lastAssessment')
    if (raw) {
      try {
        const parsed = JSON.parse(raw) as AssessmentResponse
        setAssessment(parsed)
        const keys = Object.keys(parsed.results)
        if (keys.length > 0) setSelectedScenario(keys[0])
      } catch { /* ignore */ }
    }
  }, [])

  if (!assessment) {
    return (
      <div className="max-w-4xl mx-auto text-center py-20">
        <div className="text-6xl mb-4">📊</div>
        <h2 className="text-xl font-bold text-slate-900 mb-2">No Assessment Results</h2>
        <p className="text-slate-500 mb-6">Run an assessment to see decision results here.</p>
        <Button onClick={() => window.location.href = '/assessment'}>Start New Assessment</Button>
      </div>
    )
  }

  const results = assessment.results
  const scenarioKeys = Object.keys(results)
  const currentResult: ScenarioResult | undefined = selectedScenario ? results[selectedScenario] : undefined

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Decision Dashboard</h1>
          <p className="text-sm text-slate-500">Assessment ID: <code className="bg-slate-100 px-1.5 py-0.5 rounded text-xs">{assessment.assessment_id}</code></p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => window.location.href = '/report'}>📄 View Report</Button>
          <Button size="sm" onClick={() => window.location.href = '/assessment'}>🔬 New Assessment</Button>
        </div>
      </div>

      {/* Scenario selector */}
      <div className="flex flex-wrap gap-2">
        {scenarioKeys.map(key => {
          const r = results[key]
          const isActive = key === selectedScenario
          return (
            <button
              key={key}
              onClick={() => setSelectedScenario(key)}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors border ${
                isActive ? 'bg-blue-50 border-blue-500 text-blue-700' : 'bg-white border-slate-200 text-slate-600 hover:border-slate-300'
              }`}
            >
              {r.scenario_name}
              <Badge variant={r.admissibility.state === 'admissible' ? 'default' : 'destructive'} className="ml-2 text-xs">
                {r.admissibility.state}
              </Badge>
            </button>
          )
        })}
      </div>

      {currentResult && (
        <>
          {/* Top row: Grade + Recommendation */}
          <div className="grid md:grid-cols-3 gap-4">
            {/* Grade Distribution */}
            <Card className="md:col-span-1">
              <CardHeader><CardTitle className="text-sm">Grade Distribution</CardTitle></CardHeader>
              <CardContent>
                <div className="flex items-end gap-1 h-32 mb-3">
                  {(['A','B','C','D','E'] as const).map(g => {
                    const val = currentResult.grade_distribution[g]
                    const maxVal = Math.max(...Object.values(currentResult.grade_distribution).filter(v => typeof v === 'number') as number[])
                    const pct = maxVal > 0 ? (val as number / maxVal) * 100 : 0
                    return (
                      <div key={g} className="flex-1 flex flex-col items-center gap-1">
                        <span className="text-xs text-slate-500">{(val as number).toFixed ? (val as number).toFixed(2) : val}</span>
                        <div className={`w-full rounded-t ${GRADE_COLORS[g]}`} style={{ height: `${Math.max(pct, 4)}%` }} />
                        <span className={`text-xs font-bold ${currentResult.grade_distribution.most_probable === g ? 'text-blue-600' : 'text-slate-400'}`}>{g}</span>
                      </div>
                    )
                  })}
                </div>
                <p className="text-center text-sm font-medium">
                  {currentResult.grade_distribution.most_probable
                    ? GRADE_LABELS[currentResult.grade_distribution.most_probable]
                    : 'No dominant grade'}
                </p>
              </CardContent>
            </Card>

            {/* Recommendation */}
            <Card className="md:col-span-2">
              <CardHeader><CardTitle className="text-sm">Recommendation</CardTitle></CardHeader>
              <CardContent>
                <div className="flex items-start gap-4">
                  <div className={`${ROUTE_COLORS[currentResult.recommendation.route || 'disposal'] || 'bg-slate-500'} text-white px-4 py-2 rounded-lg font-bold text-lg`}>
                    {currentResult.recommendation.route_display_name || 'Unknown'}
                  </div>
                  <div className="flex-1">
                    <div className="flex flex-wrap gap-2 mb-2">
                      {currentResult.recommendation.actions.map((a, i) => (
                        <Badge key={i} variant="outline" className="text-xs">{a}</Badge>
                      ))}
                    </div>
                    <p className="text-sm text-slate-600">
                      Intervention Level: <span className="font-medium">{currentResult.recommendation.intervention_level || 'N/A'}</span>
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Second row: Confidence + Pipeline */}
          <div className="grid md:grid-cols-2 gap-4">
            {/* Confidence */}
            <Card>
              <CardHeader><CardTitle className="text-sm">Confidence Metrics</CardTitle></CardHeader>
              <CardContent className="space-y-3">
                {[
                  { label: 'Evidence', value: currentResult.confidence.evidence, color: 'bg-emerald-500' },
                  { label: 'Model', value: currentResult.confidence.model, color: 'bg-blue-500' },
                  { label: 'Decision', value: currentResult.confidence.decision, color: 'bg-amber-500' },
                ].map(item => {
                  const pct = item.value === 'high' ? 90 : item.value === 'medium' ? 60 : item.value === 'low' ? 30 : 50
                  return (
                    <div key={item.label}>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-slate-600">{item.label}</span>
                        <span className="font-medium capitalize">{item.value}</span>
                      </div>
                      <Progress value={pct} className="h-2" />
                    </div>
                  )
                })}
                <div className="pt-2 border-t">
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-600">Composite Score</span>
                    <span className="font-bold">{currentResult.confidence.composite !== null ? `${(currentResult.confidence.composite * 100).toFixed(1)}%` : 'N/A'}</span>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Pipeline Steps */}
            <Card>
              <CardHeader><CardTitle className="text-sm">Pipeline Execution</CardTitle></CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {currentResult.pipeline_steps.map((step, i) => (
                    <div key={i} className="flex items-center gap-3 text-sm">
                      <span className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                        step.status === 'completed' ? 'bg-emerald-500 text-white' : step.status === 'skipped' ? 'bg-slate-300 text-white' : 'bg-amber-500 text-white'
                      }`}>
                        {step.status === 'completed' ? '✓' : step.status === 'skipped' ? '−' : '○'}
                      </span>
                      <span className="flex-1 text-slate-700 capitalize">{step.step.replace(/_/g, ' ')}</span>
                      {step.time_ms && <span className="text-xs text-slate-400">{step.time_ms}ms</span>}
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Third row: Explanation */}
          <Card>
            <CardHeader><CardTitle className="text-sm">Decision Explanation</CardTitle></CardHeader>
            <CardContent>
              <div className="grid md:grid-cols-3 gap-6">
                <div>
                  <h4 className="text-xs font-bold text-emerald-600 uppercase mb-2">Supporting Factors</h4>
                  <ul className="space-y-1">
                    {currentResult.explanation.supporting.length > 0
                      ? currentResult.explanation.supporting.map((s, i) => <li key={i} className="text-sm text-slate-600">• {s}</li>)
                      : <li className="text-sm text-slate-400 italic">None</li>
                    }
                  </ul>
                </div>
                <div>
                  <h4 className="text-xs font-bold text-amber-600 uppercase mb-2">Limiting Factors</h4>
                  <ul className="space-y-1">
                    {currentResult.explanation.limiting.length > 0
                      ? currentResult.explanation.limiting.map((s, i) => <li key={i} className="text-sm text-slate-600">• {s}</li>)
                      : <li className="text-sm text-slate-400 italic">None</li>
                    }
                  </ul>
                </div>
                <div>
                  <h4 className="text-xs font-bold text-red-600 uppercase mb-2">Missing Evidence Impact</h4>
                  <ul className="space-y-1">
                    {currentResult.explanation.missing_impact.length > 0
                      ? currentResult.explanation.missing_impact.map((s, i) => <li key={i} className="text-sm text-slate-600">• {s}</li>)
                      : <li className="text-sm text-slate-400 italic">None</li>
                    }
                  </ul>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Admissibility Details */}
          <Card>
            <CardHeader><CardTitle className="text-sm">Admissibility Check</CardTitle></CardHeader>
            <CardContent>
              <div className="flex flex-wrap gap-2 mb-3">
                <Badge variant="outline">Passed: {currentResult.admissibility.passed_rules}</Badge>
                {currentResult.admissibility.failed_rules.map((r, i) => (
                  <Badge key={i} variant="destructive" className="text-xs">{r}</Badge>
                ))}
              </div>
              {currentResult.admissibility.missing_evidence.length > 0 && (
                <div className="text-sm text-amber-600">
                  Missing Evidence: {currentResult.admissibility.missing_evidence.join(', ')}
                </div>
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  )
}
