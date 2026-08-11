import { Link } from 'react-router-dom'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export default function CaseStudiesPage() {
  return <div className="mx-auto max-w-5xl space-y-6">
    <header><h1 className="text-2xl font-bold">Case Studies</h1><p className="mt-1 text-sm text-slate-600">Reproducible examples that explain how OpenMGCS classifies recovered components.</p></header>
    <Card>
      <CardHeader><div className="flex flex-wrap items-start justify-between gap-3"><div><p className="text-xs font-semibold uppercase tracking-wide text-blue-700">Case 01</p><CardTitle className="mt-1">Scenario-Sensitive Reuse Grading of a Precast Concrete Wall Panel</CardTitle></div><Badge>Validated Benchmark</Badge></div></CardHeader>
      <CardContent><p className="mb-5 max-w-3xl text-sm leading-6 text-slate-600">A recovered precast concrete panel is evaluated for two different next-use scenarios using identical measured evidence.</p><Button asChild><Link to="/case-studies/case-01">View Case</Link></Button></CardContent>
    </Card>
  </div>
}
