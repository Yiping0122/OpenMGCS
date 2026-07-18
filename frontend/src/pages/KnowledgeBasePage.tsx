import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'

const SCENARIOS = [
  {
    id: 'concrete_panel_external_wall',
    name: 'Concrete Panel — External Wall (in-situ)',
    description: 'Evaluation of precast concrete wall panels for reuse in external wall applications with in-situ assessment pathway.',
    version: '1.0',
    status: 'published',
    required_evidence: ['residual_capacity', 'fire_resistance', 'surface_damage', 'connection_damage'],
    allowed_interventions: ['cleaning', 'repair', 'surface_treatment', 'coatings', 're_profile'],
    thresholds: { capacity_min: 70, fire_min: 30, damage_max: 25 },
  },
  {
    id: 'concrete_panel_internal_loadbearing',
    name: 'Concrete Panel — Internal Load-Bearing (ex-situ)',
    description: 'Evaluation of precast concrete panels for reuse as internal load-bearing walls with ex-situ assessment.',
    version: '1.0',
    status: 'published',
    required_evidence: ['residual_capacity', 'surface_damage', 'connection_damage', 'dimensional_tolerance'],
    allowed_interventions: ['cleaning', 'repair', 'surface_treatment', 're_cutting'],
    thresholds: { capacity_min: 65, damage_max: 30 },
  },
  {
    id: 'concrete_panel_internal_non_loadbearing',
    name: 'Concrete Panel — Internal Non-Load-Bearing (ex-situ)',
    description: 'Evaluation for non-structural internal wall reuse, with lower capacity requirements.',
    version: '1.0',
    status: 'published',
    required_evidence: ['surface_damage', 'connection_damage', 'dimensional_tolerance'],
    allowed_interventions: ['cleaning', 'surface_treatment', 'coatings', 're_cutting'],
    thresholds: { damage_max: 40 },
  },
  {
    id: 'cladding_reuse',
    name: 'Concrete Panel — Cladding Reuse',
    description: 'Evaluation of precast concrete panels for reuse as non-load-bearing cladding.',
    version: '1.0',
    status: 'published',
    required_evidence: ['hazardous_material_status', 'fire_resistance', 'surface_damage', 'dimensional_tolerance'],
    allowed_interventions: ['cleaning', 'repair', 'surface_treatment'],
    thresholds: { fire_min: 30, dimensional_deviation_max: 15, residual_capacity_min: 30 },
  },
]

const EVIDENCE_TYPES = [
  { id: 'residual_capacity', name: 'Residual Load-Bearing Capacity', unit: '%', types: ['number'], sources: ['laboratory_test', 'ndt', 'certificate'], critical: true },
  { id: 'fire_resistance', name: 'Fire Resistance', unit: 'min', types: ['number'], sources: ['laboratory_test', 'certificate', 'inferred'], critical: true },
  { id: 'surface_damage', name: 'Surface Damage', unit: '%', types: ['number'], sources: ['visual_inspection', 'ndt'], critical: true },
  { id: 'connection_damage', name: 'Connection Damage', unit: '', types: ['select'], options: ['none', 'minor', 'moderate', 'severe'], sources: ['visual_inspection', 'ndt'], critical: true },
  { id: 'carbonation_depth', name: 'Carbonation Depth', unit: 'mm', types: ['number'], sources: ['laboratory_test', 'ndt'], critical: false },
  { id: 'crack_width', name: 'Maximum Crack Width', unit: 'mm', types: ['number'], sources: ['visual_inspection', 'measurement'], critical: false },
  { id: 'thermal_performance', name: 'Thermal Performance (U-value)', unit: 'W/m²K', types: ['number'], sources: ['laboratory_test', 'certificate', 'inferred'], critical: false },
  { id: 'dimensional_tolerance', name: 'Dimensional Tolerance', unit: 'mm', types: ['number'], sources: ['visual_inspection', 'measurement'], critical: false },
  { id: 'moisture_content', name: 'Moisture Content', unit: '%', types: ['number'], sources: ['laboratory_test', 'measurement'], critical: false },
]

const GRADES = [
  { grade: 'A', label: 'Highest', description: 'Component can be directly reused with minimal or no intervention.', color: 'bg-emerald-500', criteria: 'All critical features within excellent thresholds. No limiting factors.' },
  { grade: 'B', label: 'Good', description: 'Component is suitable for reuse with minor interventions.', color: 'bg-lime-500', criteria: 'Most features within good thresholds. Minor limiting factors present.' },
  { grade: 'C', label: 'Conditional', description: 'Reuse possible with significant intervention, subject to further verification.', color: 'bg-amber-500', criteria: 'Some features at threshold boundaries. Moderate limiting factors.' },
  { grade: 'D', label: 'Limited', description: 'Reuse is limited to specific applications with major intervention.', color: 'bg-orange-500', criteria: 'Multiple features outside preferred thresholds. Significant limiting factors.' },
  { grade: 'E', label: 'Not Reusable', description: 'Component is not suitable for reuse in its current state.', color: 'bg-red-500', criteria: 'Critical features fail minimum thresholds. Major limiting factors or prohibitive conditions.' },
]

const INTERVENTIONS = [
  { id: 'cleaning', name: 'Cleaning', level: 'minimal', description: 'Removal of dirt, debris, and surface contaminants.' },
  { id: 'surface_treatment', name: 'Surface Treatment', level: 'minor', description: 'Grinding, patching, or sealing of minor surface defects.' },
  { id: 'coatings', name: 'Protective Coatings', level: 'minor', description: 'Application of protective paints or sealants.' },
  { id: 'repair', name: 'Repair', level: 'moderate', description: 'Structural repair of cracks, spalling, or connection damage.' },
  { id: 're_profile', name: 'Re-profiling', level: 'significant', description: 'Modification of surface profile to meet dimensional requirements.' },
  { id: 're_cutting', name: 'Re-cutting', level: 'significant', description: 'Cutting to new dimensions, with material loss.' },
]

export default function KnowledgeBasePage() {
  const [search, setSearch] = useState('')

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Knowledge Base</h1>
        <p className="text-sm text-slate-500">Reference documentation for MGCS assessment scenarios, evidence types, and A–E grading. Units and criteria may include %, W/m²K, CO₂, ≥ and ≤.</p>
      </div>

      <label htmlFor="knowledge-search" className="sr-only">Search the Knowledge Base</label>
      <input
        id="knowledge-search"
        type="text"
        placeholder="Search knowledge base..."
        value={search}
        onChange={e => setSearch(e.target.value.toLowerCase())}
        className="w-full px-4 py-2 rounded-lg border border-slate-200 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
      />

      <Tabs defaultValue="scenarios">
        <TabsList className="grid h-auto w-full grid-cols-2 sm:grid-cols-4">
          <TabsTrigger value="scenarios">Scenarios</TabsTrigger>
          <TabsTrigger value="evidence">Evidence Types</TabsTrigger>
          <TabsTrigger value="grades">MGCS Grades</TabsTrigger>
          <TabsTrigger value="interventions">Interventions</TabsTrigger>
        </TabsList>

        {/* Scenarios */}
        <TabsContent value="scenarios" className="space-y-4">
          {SCENARIOS.filter(s => !search || s.name.toLowerCase().includes(search) || s.description.toLowerCase().includes(search)).map(sc => (
            <Card key={sc.id}>
              <CardHeader>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <CardTitle className="text-base">{sc.name}</CardTitle>
                    <p className="text-sm text-slate-500 mt-1">{sc.description}</p>
                  </div>
                  <Badge variant={sc.status === 'published' ? 'default' : 'secondary'}>{sc.status}</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div>
                  <p className="text-xs font-medium text-slate-500 uppercase mb-1">Required Evidence</p>
                  <div className="flex flex-wrap gap-1">
                    {sc.required_evidence.map(e => <Badge key={e} variant="outline" className="text-xs">{e}</Badge>)}
                  </div>
                </div>
                <div>
                  <p className="text-xs font-medium text-slate-500 uppercase mb-1">Allowed Interventions</p>
                  <div className="flex flex-wrap gap-1">
                    {sc.allowed_interventions.map(i => <Badge key={i} variant="outline" className="text-xs">{i}</Badge>)}
                  </div>
                </div>
                <div>
                  <p className="text-xs font-medium text-slate-500 uppercase mb-1">Thresholds</p>
                  <dl className="grid gap-1 rounded bg-slate-100 p-3 text-sm sm:grid-cols-3">
                    {Object.entries(sc.thresholds).map(([key, value]) => (
                      <div key={key} className="min-w-0"><dt className="break-words text-slate-500">{key.replaceAll('_', ' ')}</dt><dd className="font-medium text-slate-900">{value}</dd></div>
                    ))}
                  </dl>
                </div>
              </CardContent>
            </Card>
          ))}
        </TabsContent>

        {/* Evidence Types */}
        <TabsContent value="evidence">
          <Card className="overflow-hidden">
            <CardContent className="overflow-x-auto pt-6">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Feature</TableHead>
                    <TableHead>Unit</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>Sources</TableHead>
                    <TableHead>Critical</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {EVIDENCE_TYPES.filter(e => !search || e.name.toLowerCase().includes(search)).map(e => (
                    <TableRow key={e.id}>
                      <TableCell className="font-medium">{e.name}</TableCell>
                      <TableCell>{e.unit || '—'}</TableCell>
                      <TableCell>{e.types.join(', ')}</TableCell>
                      <TableCell>{e.sources.join(', ')}</TableCell>
                      <TableCell>{e.critical ? <Badge className="bg-red-500">Yes</Badge> : <Badge variant="outline">No</Badge>}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        {/* Grades */}
        <TabsContent value="grades" className="space-y-4">
          {GRADES.filter(g => !search || g.label.toLowerCase().includes(search) || g.description.toLowerCase().includes(search)).map(g => (
            <Card key={g.grade}>
              <CardContent className="pt-6">
                <div className="flex flex-col items-start gap-4 sm:flex-row">
                  <div className={`${g.color} text-white w-12 h-12 rounded-lg flex items-center justify-center text-xl font-bold flex-shrink-0`}>
                    {g.grade}
                  </div>
                  <div className="flex-1">
                    <h3 className="font-bold text-slate-900">Grade {g.grade} — {g.label}</h3>
                    <p className="text-sm text-slate-600 mt-1">{g.description}</p>
                    <p className="text-xs text-slate-500 mt-2"><strong>Criteria:</strong> {g.criteria}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </TabsContent>

        {/* Interventions */}
        <TabsContent value="interventions">
          <Card className="overflow-hidden">
            <CardContent className="overflow-x-auto pt-6">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Intervention</TableHead>
                    <TableHead>Level</TableHead>
                    <TableHead>Description</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {INTERVENTIONS.filter(i => !search || i.name.toLowerCase().includes(search)).map(i => (
                    <TableRow key={i.id}>
                      <TableCell className="font-medium">{i.name}</TableCell>
                      <TableCell>
                        <Badge variant={i.level === 'minimal' ? 'default' : i.level === 'minor' ? 'secondary' : i.level === 'moderate' ? 'outline' : 'destructive'}>
                          {i.level}
                        </Badge>
                      </TableCell>
                      <TableCell className="text-sm">{i.description}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
