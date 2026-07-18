import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'

export default function AboutPage() {
  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div className="text-center py-8">
        <div className="text-6xl mb-4">♻️</div>
        <h1 className="text-3xl font-bold text-slate-900 mb-2">OpenMGCS</h1>
        <p className="text-lg text-slate-500">Open-Source MGCS Reuse Decision Platform</p>
        <p className="text-sm text-slate-400 mt-1">Version 0.5.0 — MIT License</p>
      </div>

      <Card>
        <CardHeader><CardTitle>What is OpenMGCS?</CardTitle></CardHeader>
        <CardContent className="space-y-3 text-sm text-slate-600">
          <p>
            OpenMGCS is an open-source decision support platform for evaluating the reuse potential of building components
            using the Multi-Level Grading and Classification System (MGCS). It provides structured, evidence-based assessments
            that help architects, engineers, and demolition contractors make informed decisions about component recovery and reuse.
          </p>
          <p>
            The platform implements a four-layer decision pipeline: Evidence Validation → Rule Checking → Decision Strategy →
            Recommendation, with full auditability and confidence scoring at each step.
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Anonymous-use privacy model</CardTitle></CardHeader>
        <CardContent className="text-sm text-slate-600">OpenMGCS v0.5 processes an assessment immediately and returns the result to the current browser session. The public server does not permanently store assessment inputs or reports. Download or print the report before leaving the session.</CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Key Features</CardTitle></CardHeader>
        <CardContent>
          <ul className="space-y-2 text-sm text-slate-600">
            <li className="flex items-start gap-2"><span className="text-emerald-500 font-bold">✓</span> <strong>Plugin-based decision strategies</strong> — Swap Bayesian, rule-based, or custom strategies without code changes</li>
            <li className="flex items-start gap-2"><span className="text-emerald-500 font-bold">✓</span> <strong>Scenario-driven assessments</strong> — Four research-demo profiles for precast concrete wall panels</li>
            <li className="flex items-start gap-2"><span className="text-emerald-500 font-bold">✓</span> <strong>Full audit trail</strong> — Every decision is traceable to its evidence sources and rules</li>
            <li className="flex items-start gap-2"><span className="text-emerald-500 font-bold">✓</span> <strong>Confidence scoring</strong> — Multi-dimensional confidence metrics (evidence, model, decision)</li>
            <li className="flex items-start gap-2"><span className="text-emerald-500 font-bold">✓</span> <strong>Open API</strong> — RESTful API for integration with BIM tools and other workflows</li>
            <li className="flex items-start gap-2"><span className="text-emerald-500 font-bold">✓</span> <strong>Open source</strong> — MIT licensed, community contributions welcome</li>
          </ul>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Architecture</CardTitle></CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-center">
            {[
              { layer: 'Frontend', tech: 'React + TypeScript + Tailwind', color: 'bg-blue-50 text-blue-700' },
              { layer: 'API', tech: 'FastAPI + OpenAPI', color: 'bg-emerald-50 text-emerald-700' },
              { layer: 'Decision Core', tech: 'Python + Pydantic v2', color: 'bg-amber-50 text-amber-700' },
              { layer: 'Persistence', tech: 'No server persistence', color: 'bg-purple-50 text-purple-700' },
            ].map(item => (
              <div key={item.layer} className={`${item.color} p-3 rounded-lg`}>
                <p className="font-bold text-sm">{item.layer}</p>
                <p className="text-xs mt-1">{item.tech}</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Decision Pipeline</CardTitle></CardHeader>
        <CardContent>
          <div className="flex flex-wrap items-center gap-2 text-sm">
            {['Evidence Validation', 'Rule Checking', 'Decision Strategy', 'Recommendation', 'Explanation', 'Confidence', 'Audit'].map((step, i) => (
              <div key={step} className="flex items-center gap-2">
                <span className="bg-slate-100 px-3 py-1.5 rounded-lg font-medium text-slate-700">{step}</span>
                {i < 6 && <span className="text-slate-300">→</span>}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle>Citation</CardTitle></CardHeader>
        <CardContent>
          <p className="text-sm text-slate-600 mb-3">
            If you use OpenMGCS in your research or project, please cite:
          </p>
          <pre className="text-xs bg-slate-100 p-3 rounded-lg overflow-x-auto">
{`@software{openmgcs,
  title = {OpenMGCS: Open-Source MGCS Reuse Decision Platform},
  version = {0.5.0},
  license = {MIT},
  year = {2026}
}`}
          </pre>
        </CardContent>
      </Card>

      <div className="flex flex-wrap justify-center gap-3 pb-8">
        <Button variant="outline" onClick={() => window.open('https://github.com/openmgcs/openmgcs', '_blank')}>
          🐙 GitHub Repository
        </Button>
        <Button variant="outline" onClick={() => window.open('/docs', '_blank')}>
          📖 Documentation
        </Button>
        <Button onClick={() => window.location.href = '/assessment'}>
          🔬 Try Assessment
        </Button>
      </div>
    </div>
  )
}
