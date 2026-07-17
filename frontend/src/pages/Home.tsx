import { Link } from 'react-router'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export default function Home() {
  return (
    <div className="max-w-5xl mx-auto space-y-8">
      {/* Hero */}
      <div className="bg-gradient-to-br from-blue-600 to-indigo-700 text-white rounded-2xl p-10 text-center">
        <h1 className="text-4xl font-bold mb-3 drop-shadow-sm">OpenMGCS</h1>
        <p className="text-lg mb-6 max-w-2xl mx-auto text-white/95">
          Open-source, evidence-aware, and explainable platform for evaluating whether
          end-of-life building components can be reused.
        </p>
        <div className="flex flex-wrap gap-3 justify-center">
          <Link to="/assessment">
            <Button size="lg" className="bg-white text-blue-600 hover:bg-slate-100 font-semibold">
              🚀 Start Assessment
            </Button>
          </Link>
          <Link to="/knowledge">
            <Button size="lg" className="bg-white/20 text-white border border-white/30 hover:bg-white/30 backdrop-blur-sm">
              📚 Knowledge Base
            </Button>
          </Link>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { label: 'Component Types', value: '1', sub: 'Precast Concrete' },
          { label: 'Scenarios', value: '4', sub: 'Target-use pathways' },
          { label: 'Grade Scale', value: 'A–E', sub: 'Bayesian probabilistic' },
          { label: 'Pipeline Steps', value: '7', sub: 'Auditable workflow' },
        ].map(s => (
          <Card key={s.label}>
            <CardContent className="pt-6 text-center">
              <div className="text-2xl font-bold text-blue-600">{s.value}</div>
              <div className="text-sm font-medium text-slate-700 mt-1">{s.label}</div>
              <div className="text-xs text-slate-400 mt-0.5">{s.sub}</div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Pipeline */}
      <Card>
        <CardHeader>
          <CardTitle>Decision Pipeline</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-7 gap-2">
            {['Evidence\nValidation', 'Rule\nChecking', 'Decision\nStrategy', 'Recommendation', 'Explanation', 'Confidence', 'Audit\nLog'].map((step, i) => (
              <div key={i} className="text-center">
                <div className="w-10 h-10 rounded-full bg-blue-600 text-white flex items-center justify-center text-sm font-bold mx-auto mb-1">
                  {i + 1}
                </div>
                <div className="text-xs text-slate-500 whitespace-pre-line leading-tight">{step}</div>
                {i < 6 && <div className="hidden md:block text-blue-600 text-lg mt-1">→</div>}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Two columns */}
      <div className="grid md:grid-cols-2 gap-6">
        <Card>
          <CardHeader><CardTitle className="text-base">✅ V3 Scope</CardTitle></CardHeader>
          <CardContent className="text-sm text-slate-600 space-y-1.5">
            <p>Precast concrete wall panels</p>
            <p>In-situ and ex-situ pathways</p>
            <p>4 target-use scenarios (YAML-configured)</p>
            <p>Plugin-based decision strategies</p>
            <p>Bayesian A–E grading</p>
            <p>Scenario comparison & explanation</p>
            <p>React web frontend + FastAPI backend</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader><CardTitle className="text-base">❌ Excluded from V3</CardTitle></CardHeader>
          <CardContent className="text-sm text-slate-400 space-y-1.5">
            <p>LCA / LCC calculations</p>
            <p>IFC/BIM import</p>
            <p>Computer vision</p>
            <p>User accounts / multi-project</p>
            <p>PDF formal reports</p>
            <p>Knowledge Graph</p>
          </CardContent>
        </Card>
      </div>

      {/* Research notice */}
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 text-sm text-amber-800">
        <strong>⚠️ Research Demonstrator</strong> — All thresholds are illustrative defaults labelled as
        "Research Demo — not a certification standard." Verify outputs against project-specific
        requirements and local regulations.
      </div>
    </div>
  )
}
