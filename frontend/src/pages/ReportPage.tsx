import { useState, useEffect } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import type { AssessmentResponse, ScenarioResult } from '../types/api'

interface SavedAssessment {
  id: string
  timestamp: string
  component_id: string
  results: Record<string, ScenarioResult>
}

function downloadJson(data: object, filename: string) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

function downloadCsv(assessment: AssessmentResponse | SavedAssessment) {
  const rows: string[] = []
  rows.push('Scenario ID,Scenario Name,Admissibility,Grade A,Grade B,Grade C,Grade D,Grade E,Most Probable,Route,Intervention,Confidence Evidence,Confidence Model,Confidence Decision,Composite')
  Object.entries(assessment.results).forEach(([key, r]) => {
    rows.push([
      key, r.scenario_name, r.admissibility.state,
      r.grade_distribution.A, r.grade_distribution.B, r.grade_distribution.C,
      r.grade_distribution.D, r.grade_distribution.E, r.grade_distribution.most_probable || '',
      r.recommendation.route || '', r.recommendation.intervention_level || '',
      r.confidence.evidence, r.confidence.model, r.confidence.decision,
      r.confidence.composite !== null ? r.confidence.composite.toFixed(4) : '',
    ].map(v => `"${String(v).replace(/"/g, '""')}"`).join(','))
  })
  const blob = new Blob([rows.join('\n')], { type: 'text/csv' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  const id = 'assessment_id' in assessment ? assessment.assessment_id : assessment.id
  a.download = `assessment-${id}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

export default function ReportPage() {
  const [assessments, setAssessments] = useState<SavedAssessment[]>([])
  const [current, setCurrent] = useState<AssessmentResponse | null>(null)

  useEffect(() => {
    // Load current assessment from session
    const raw = sessionStorage.getItem('lastAssessment')
    if (raw) {
      try {
        setCurrent(JSON.parse(raw))
      } catch { /* ignore */ }
    }
    // Load history from localStorage
    const history: SavedAssessment[] = []
    for (let i = 0; i < localStorage.length; i++) {
      const k = localStorage.key(i)
      if (k?.startsWith('assessment-')) {
        try { history.push(JSON.parse(localStorage.getItem(k)!)) } catch { /* skip */ }
      }
    }
    history.sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())
    setAssessments(history)
  }, [])

  const saveCurrent = () => {
    if (!current) return
    const saved: SavedAssessment = {
      id: current.assessment_id,
      timestamp: new Date().toISOString(),
      component_id: current.component_id,
      results: current.results,
    }
    localStorage.setItem(`assessment-${saved.id}`, JSON.stringify(saved))
    setAssessments(prev => [saved, ...prev])
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Assessment Reports</h1>
          <p className="text-sm text-slate-500">Export and manage assessment results</p>
        </div>
      </div>

      {/* Current Assessment */}
      {current && (
        <Card className="border-blue-200 bg-blue-50/30">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className="text-base">Current Assessment</CardTitle>
              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={() => downloadJson(current, `assessment-${current.assessment_id}.json`)}>
                  ⬇ JSON
                </Button>
                <Button variant="outline" size="sm" onClick={() => downloadCsv(current)}>
                  ⬇ CSV
                </Button>
                <Button size="sm" onClick={saveCurrent}>💾 Save to History</Button>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-sm text-slate-600 space-y-1">
              <p><strong>ID:</strong> <code>{current.assessment_id}</code></p>
              <p><strong>Component:</strong> {current.component_id}</p>
              <p><strong>Status:</strong> <Badge>{current.status}</Badge></p>
              <p><strong>Scenarios Evaluated:</strong> {Object.keys(current.results).length}</p>
            </div>
          </CardContent>
        </Card>
      )}

      {/* History */}
      <Card>
        <CardHeader><CardTitle className="text-base">Assessment History ({assessments.length})</CardTitle></CardHeader>
        <CardContent>
          {assessments.length === 0 ? (
            <p className="text-sm text-slate-400 text-center py-8">No saved assessments. Run an assessment and save it to see it here.</p>
          ) : (
            <div className="space-y-3">
              {assessments.map(a => (
                <div key={a.id} className="flex items-center justify-between p-3 rounded-lg border border-slate-200 hover:border-slate-300 transition-colors">
                  <div>
                    <p className="text-sm font-medium text-slate-900">{a.component_id}</p>
                    <p className="text-xs text-slate-500">
                      {a.id} · {new Date(a.timestamp).toLocaleString()} · {Object.keys(a.results).length} scenarios
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <Button variant="ghost" size="sm" onClick={() => downloadJson(a, `assessment-${a.id}.json`)}>JSON</Button>
                    <Button variant="ghost" size="sm" onClick={() => downloadCsv(a)}>CSV</Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
