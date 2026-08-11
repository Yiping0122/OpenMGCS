import { useState, useEffect, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Checkbox } from '@/components/ui/checkbox'
import { Badge } from '@/components/ui/badge'
import { api, checkHealth } from '../lib/api'
import type { ScenarioInfo } from '../types/api'

// ─── Feature Definitions ───────────────────────────────────────────

interface FeatureDef {
  id: string
  name: string
  unit: string
  type: 'number' | 'select'
  required: boolean
  min: number | null
  max: number | null
  defaultSource: string
  defaultReliability: string
  placeholder: string
  options?: { value: string; label: string }[]
}

const FEATURES: FeatureDef[] = [
  {
    id: 'residual_capacity', name: 'Residual Load-Bearing Capacity', unit: '%', type: 'number',
    required: true, min: 0, max: 150, defaultSource: 'ndt', defaultReliability: 'medium', placeholder: 'e.g. 82',
  },
  {
    id: 'fire_resistance', name: 'Fire Resistance', unit: 'min', type: 'number',
    required: true, min: 0, max: 600, defaultSource: 'certificate', defaultReliability: 'high', placeholder: 'e.g. 110',
  },
  {
    id: 'surface_damage', name: 'Surface Damage', unit: '%', type: 'number',
    required: true, min: 0, max: 100, defaultSource: 'visual_inspection', defaultReliability: 'medium', placeholder: 'e.g. 15',
  },
  {
    id: 'carbonation_depth', name: 'Carbonation Depth', unit: 'mm', type: 'number',
    required: false, min: 0, max: 200, defaultSource: 'laboratory_test', defaultReliability: 'high', placeholder: 'e.g. 7',
  },
  {
    id: 'crack_width', name: 'Maximum Crack Width', unit: 'mm', type: 'number',
    required: false, min: 0, max: 20, defaultSource: 'visual_inspection', defaultReliability: 'medium', placeholder: 'e.g. 0.2',
  },
  {
    id: 'connection_damage', name: 'Connection Damage', unit: '', type: 'select',
    required: true, min: null, max: null, defaultSource: 'visual_inspection', defaultReliability: 'medium', placeholder: '',
    options: [
      { value: 'none', label: 'None' },
      { value: 'minor', label: 'Minor' },
      { value: 'moderate', label: 'Moderate' },
      { value: 'severe', label: 'Severe' },
    ],
  },
  {
    id: 'hazardous_material_status', name: 'Hazardous Material Status', unit: '', type: 'select',
    required: true, min: null, max: null, defaultSource: 'laboratory_test', defaultReliability: 'high', placeholder: '',
    options: [
      { value: 'not_detected', label: 'Not Detected' },
      { value: 'detected', label: 'Detected' },
      { value: 'unknown', label: 'Unknown' },
    ],
  },
  {
    id: 'thermal_performance', name: 'Thermal Performance (U-value)', unit: 'W/m²K', type: 'number',
    required: false, min: 0, max: 10, defaultSource: 'certificate', defaultReliability: 'high', placeholder: 'e.g. 0.35',
  },
  {
    id: 'dimensional_tolerance', name: 'Dimensional Tolerance', unit: 'mm', type: 'number',
    required: false, min: 0, max: 500, defaultSource: 'visual_inspection', defaultReliability: 'medium', placeholder: 'e.g. 5',
  },
]

const SOURCES = ['visual_inspection', 'ndt', 'laboratory_test', 'certificate', 'maintenance_record', 'inferred', 'user_estimate', 'unknown']
const RELIABILITIES = ['high', 'medium', 'low', 'unknown']

const SOURCE_LABELS: Record<string, string> = {
  visual_inspection: 'Visual Inspection',
  ndt: 'NDT',
  laboratory_test: 'Laboratory Test',
  certificate: 'Certificate',
  maintenance_record: 'Maintenance Record',
  inferred: 'Inferred',
  user_estimate: 'User Estimate',
  unknown: 'Unknown / Not Specified',
}

// ─── Evidence State ────────────────────────────────────────────────

interface EvidenceState {
  feature_id: string
  feature_display_name: string
  value: number | string | null
  unit: string | null
  source_type: string
  reliability_class: string
  notes: string
  is_missing: boolean
}

interface AssessmentPrefill {
  benchmark_case_id: string
  benchmark_scenario_id: string
  notice: string
  component: { component_id: string; assessment_pathway: 'in_situ' | 'ex_situ'; original_use: string; age_years: number }
  evidence: Array<Partial<EvidenceState> & Pick<EvidenceState, 'feature_id' | 'value'>>
}

function readAssessmentPrefill(): AssessmentPrefill | null {
  try { return JSON.parse(sessionStorage.getItem('assessmentPrefill') || 'null') } catch { return null }
}

function createInitialEvidence(prefill: AssessmentPrefill | null = null): EvidenceState[] {
  return FEATURES.map(f => {
    const loaded = prefill?.evidence.find(item => item.feature_id === f.id)
    return {
    feature_id: f.id,
    feature_display_name: f.name,
    value: loaded?.value ?? null,
    unit: f.unit || null,
    source_type: loaded?.source_type ?? f.defaultSource,
    reliability_class: loaded?.reliability_class ?? f.defaultReliability,
    notes: loaded?.notes ?? '',
    is_missing: loaded ? false : true,
  }})
}

// ─── Component ─────────────────────────────────────────────────────

export default function AssessmentPage() {
  const navigate = useNavigate()
  const [prefill] = useState(readAssessmentPrefill)
  const [step, setStep] = useState(1)
  const [scenarios, setScenarios] = useState<ScenarioInfo[]>([])
  const [selectedScenarios, setSelectedScenarios] = useState<string[]>([])
  const [loading, setLoading] = useState(false)
  const [apiError, setApiError] = useState('')
  const [apiHealthy, setApiHealthy] = useState<boolean | null>(null)
  const [apiErrorType, setApiErrorType] = useState<string>('')
  const [scenariosLoading, setScenariosLoading] = useState(true)

  const [component, setComponent] = useState(() => prefill?.component ?? {
    component_id: 'PCP-0001',
    assessment_pathway: 'ex_situ' as 'in_situ' | 'ex_situ',
    original_use: 'external_wall',
    age_years: 25,
  })

  const [evidence, setEvidence] = useState<EvidenceState[]>(() => createInitialEvidence(prefill))
  const [validationErrors, setValidationErrors] = useState<string[]>([])

  // Health check on mount
  const runHealthCheck = useCallback(async () => {
    setApiHealthy(null)
    setApiError('')
    setApiErrorType('')
    const h = await checkHealth()
    setApiHealthy(h.ok)
    if (!h.ok) {
      setApiErrorType(h.errorType || 'unknown')
      setApiError(`Decision service is currently unavailable (${h.error}). Please check the API connection.`)
      setScenariosLoading(false)
    } else {
      loadScenarios()
    }
  }, [])

  useEffect(() => { runHealthCheck() }, [runHealthCheck])

  const loadScenarios = async () => {
    setScenariosLoading(true)
    setApiError('')
    try {
      const r = await api.scenarios()
      setScenarios(r.scenarios)
    } catch (e: any) {
      setApiError(e.message || 'Failed to load scenarios. Please try again.')
      setScenarios([])
    } finally {
      setScenariosLoading(false)
    }
  }

  const updateEvidence = (index: number, field: keyof EvidenceState, value: any) => {
    setEvidence(prev => prev.map((e, i) => {
      if (i !== index) return e
      const updated = { ...e, [field]: value }
      if (field === 'value') {
        updated.is_missing = value === null || value === ''
      }
      if (field === 'is_missing' && value === true) {
        updated.value = null
      }
      return updated
    }))
    setValidationErrors([])
  }

  const validateStep2 = (): boolean => {
    const errors: string[] = []
    evidence.forEach((e, i) => {
      const feat = FEATURES[i]
      if (!e.is_missing && feat.type === 'number' && e.value !== null) {
        const num = Number(e.value)
        if (!Number.isFinite(num)) errors.push(`${feat.name} must be a number`)
        if (feat.min !== null && num < feat.min) errors.push(`${feat.name} must be >= ${feat.min}${feat.unit ? ' ' + feat.unit : ''}`)
        if (feat.max !== null && num > feat.max) errors.push(`${feat.name} must be <= ${feat.max}${feat.unit ? ' ' + feat.unit : ''}`)
      }
    })
    setValidationErrors(errors)
    return errors.length === 0
  }

  const handleAssess = async () => {
    if (selectedScenarios.length === 0 || !validateStep2()) return
    setLoading(true); setApiError('')
    try {
      const payload = {
        assessment_id: `A-${Date.now().toString(36).toUpperCase()}`,
        component: {
          ...component,
          component_type: 'precast_concrete_wall_panel',
          dimensions: { width_mm: 3600, height_mm: 2700, thickness_mm: 200 },
          disassembly_condition: 'good',
          connection_damage: evidence.find(e => e.feature_id === 'connection_damage')?.value || 'minor',
          hazardous_material_status: evidence.find(e => e.feature_id === 'hazardous_material_status')?.value || 'not_detected',
          documentation_completeness: 'partial',
        },
        evidence: evidence.map(e => ({
            feature_id: e.feature_id,
            feature_display_name: e.feature_display_name,
            value: e.value,
            unit: e.unit,
            source_type: e.source_type,
            reliability_class: e.reliability_class,
            notes: e.notes || undefined,
            is_missing: e.is_missing,
          })),
        scenarios: selectedScenarios,
      }
      const result = await api.assess(payload)
      sessionStorage.setItem('lastAssessment', JSON.stringify(result))
      navigate('/dashboard')
    } catch (e: any) {
      setApiError(e.message || 'Assessment failed. Please check the connection and try again.')
    } finally {
      setLoading(false)
    }
  }

  const StepIndicator = () => (
    <div className="flex items-center gap-1">
      {[1, 2, 3].map(s => (
        <div key={s} className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold transition-colors ${
          s === step ? 'bg-blue-600 text-white' : s < step ? 'bg-emerald-500 text-white' : 'bg-slate-200 text-slate-500'
        }`}>{s < step ? '✓' : s}</div>
      ))}
    </div>
  )

  return (
    <div className="max-w-4xl mx-auto">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <h1 className="text-2xl font-bold text-slate-900">New Assessment</h1>
        <StepIndicator />
      </div>
      <p className="mb-4 rounded-lg border border-blue-200 bg-blue-50 p-3 text-sm text-blue-950">OpenMGCS v0.5 is an anonymous research demonstrator. Assessment inputs and reports are not permanently stored on the OpenMGCS server. Download or print your report before leaving the session.</p>
      {prefill && <p className="mb-4 rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm font-medium text-amber-950">{prefill.notice} Loaded context: {prefill.benchmark_scenario_id}. The benchmark scenarios are explanatory models; select an implemented assessment profile in Step 3 to run the main workflow.</p>}

      {/* API Status */}
      {apiHealthy === false && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="text-red-500 text-lg">●</span>
              <span className="text-red-700 font-medium text-sm">Decision service unavailable</span>
              {apiErrorType && apiErrorType !== 'unknown' && (
                <Badge variant="outline" className="text-xs text-red-600 border-red-300">{apiErrorType}</Badge>
              )}
            </div>
            <Button variant="outline" size="sm" onClick={runHealthCheck}>Retry Connection</Button>
          </div>
          <p className="text-red-600 text-xs mt-1">{apiError}</p>
        </div>
      )}
      {apiHealthy === true && (
        <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-2 mb-4 flex items-center gap-2">
          <span className="text-emerald-500">●</span>
          <span className="text-emerald-700 text-xs font-medium">Decision service connected</span>
        </div>
      )}

      {apiError && apiHealthy !== false && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3 mb-4 text-red-600 text-sm">{apiError}</div>
      )}

      {validationErrors.length > 0 && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-3 mb-4">
          <p className="text-amber-800 font-medium text-sm mb-1">Please fix the following issues:</p>
          <ul className="list-disc list-inside text-amber-700 text-xs space-y-0.5">
            {validationErrors.map((err, i) => <li key={i}>{err}</li>)}
          </ul>
        </div>
      )}

      {/* ─── Step 1: Component Profile ───────────────────────────── */}
      {step === 1 && (
        <Card>
          <CardHeader><CardTitle>1. Component Profile</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div className="grid md:grid-cols-2 gap-4">
              <div><Label htmlFor="component-id">Component ID *</Label><Input id="component-id" pattern="[A-Z]{2,4}-[0-9]{4,}" aria-describedby="component-id-help" value={component.component_id} onChange={e => setComponent(c => ({ ...c, component_id: e.target.value.toUpperCase() }))} /><p id="component-id-help" className="text-xs text-slate-500 mt-1">Format: 2–4 letters, hyphen, then at least 4 digits.</p></div>
              <div><Label>Assessment Pathway *</Label>
                <Select value={component.assessment_pathway} onValueChange={v => setComponent(c => ({ ...c, assessment_pathway: v as any }))}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent><SelectItem value="in_situ">In-situ</SelectItem><SelectItem value="ex_situ">Ex-situ</SelectItem></SelectContent>
                </Select>
              </div>
              <div><Label>Original Use *</Label>
                <Select value={component.original_use} onValueChange={v => setComponent(c => ({ ...c, original_use: v }))}>
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem value="external_wall">External Wall</SelectItem>
                    <SelectItem value="internal_loadbearing_wall">Internal Load-Bearing</SelectItem>
                    <SelectItem value="internal_non_loadbearing_wall">Internal Non-Load-Bearing</SelectItem>
                    <SelectItem value="cladding">Cladding</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div><Label>Age (years)</Label><Input type="number" min={0} max={200} value={component.age_years} onChange={e => setComponent(c => ({ ...c, age_years: Number(e.target.value) }))} /></div>
            </div>
            <div className="flex justify-end"><Button onClick={() => setStep(2)}>Next: Evidence →</Button></div>
          </CardContent>
        </Card>
      )}

      {/* ─── Step 2: Evidence & Inspection ───────────────────────── */}
      {step === 2 && (
        <Card>
          <CardHeader>
            <CardTitle>2. Evidence & Inspection</CardTitle>
            <p className="text-xs text-slate-500 mt-1">
              Enter only evidence that is available. Required evidence is scenario-specific and is evaluated by the decision pipeline.
            </p>
          </CardHeader>
          <CardContent className="space-y-3">
            {FEATURES.map((feat, i) => {
              const ev = evidence[i]
              const isMissing = ev.is_missing
              return (
                <div key={feat.id} className={`p-3 rounded-lg border transition-colors ${
                  isMissing && feat.required ? 'border-amber-200 bg-amber-50/30' : 'border-slate-100 bg-slate-50/50'
                }`}>
                  {/* Name + missing toggle */}
                  <div className="flex items-center justify-between mb-2">
                    <Label className="text-sm font-medium">
                      {feat.name}
                      {feat.unit ? ` (${feat.unit})` : ''}
                    </Label>
                    <div className="flex items-center gap-2">
                      <Checkbox
                        id={`missing-${feat.id}`}
                        checked={isMissing}
                        onCheckedChange={v => updateEvidence(i, 'is_missing', v === true)}
                      />
                      <Label htmlFor={`missing-${feat.id}`} className="text-xs text-slate-500 cursor-pointer">Not available</Label>
                    </div>
                  </div>

                  {/* Input row */}
                  {!isMissing ? (
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                      {/* Value */}
                      <div className="md:col-span-1">
                        <Label className="text-xs text-slate-500">Value</Label>
                        <div className="relative">
                          {feat.type === 'select' && feat.options ? (
                            <Select value={String(ev.value ?? '')} onValueChange={v => updateEvidence(i, 'value', v)}>
                              <SelectTrigger className="h-8 text-sm"><SelectValue /></SelectTrigger>
                              <SelectContent>
                                {feat.options.map(o => <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>)}
                              </SelectContent>
                            </Select>
                          ) : (
                            <>
                              <Input
                                type="number"
                                step="0.01"
                                min={feat.min ?? undefined}
                                max={feat.max ?? undefined}
                                className="h-8 text-sm pr-10"
                                value={ev.value ?? ''}
                                placeholder={feat.placeholder || 'Enter value'}
                                onChange={e => {
                                  const val = e.target.value === '' ? null : parseFloat(e.target.value)
                                  updateEvidence(i, 'value', val)
                                }}
                              />
                              {feat.unit && (
                                <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-slate-400 pointer-events-none">
                                  {feat.unit}
                                </span>
                              )}
                            </>
                          )}
                        </div>
                      </div>
                      {/* Source */}
                      <div>
                        <Label className="text-xs text-slate-500">Source</Label>
                        <Select value={ev.source_type} onValueChange={v => updateEvidence(i, 'source_type', v)}>
                          <SelectTrigger className="h-8 text-sm"><SelectValue /></SelectTrigger>
                          <SelectContent>
                            {SOURCES.map(s => <SelectItem key={s} value={s}>{SOURCE_LABELS[s] || s}</SelectItem>)}
                          </SelectContent>
                        </Select>
                      </div>
                      {/* Reliability */}
                      <div>
                        <Label className="text-xs text-slate-500">Reliability</Label>
                        <Select value={ev.reliability_class} onValueChange={v => updateEvidence(i, 'reliability_class', v)}>
                          <SelectTrigger className="h-8 text-sm"><SelectValue /></SelectTrigger>
                          <SelectContent>
                            {RELIABILITIES.map(r => <SelectItem key={r} value={r}>{r}</SelectItem>)}
                          </SelectContent>
                        </Select>
                      </div>
                      {/* Notes */}
                      <div>
                        <Label className="text-xs text-slate-500">Notes</Label>
                        <Input className="h-8 text-sm" placeholder="Optional..." value={ev.notes} onChange={e => updateEvidence(i, 'notes', e.target.value)} />
                      </div>
                    </div>
                  ) : (
                    <p className="text-xs text-slate-400 italic">Marked as missing — will be excluded from assessment</p>
                  )}
                </div>
              )
            })}
            <div className="flex justify-between pt-4">
              <Button variant="outline" onClick={() => setStep(1)}>← Back</Button>
              <Button onClick={() => { if (validateStep2()) setStep(3) }}>Next: Scenarios →</Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* ─── Step 3: Scenarios ───────────────────────────────────── */}
      {step === 3 && (
        <Card>
          <CardHeader><CardTitle>3. Select Target Scenarios</CardTitle></CardHeader>
          <CardContent>
            {scenariosLoading && (
              <div className="grid md:grid-cols-2 gap-4 mb-6">
                {[1, 2, 3, 4].map(n => (
                  <div key={n} className="p-4 rounded-xl border border-slate-100 animate-pulse">
                    <div className="h-4 bg-slate-200 rounded w-3/4 mb-2" />
                    <div className="h-3 bg-slate-200 rounded w-full mb-1" />
                    <div className="h-3 bg-slate-200 rounded w-1/2" />
                  </div>
                ))}
              </div>
            )}

            {!scenariosLoading && scenarios.length === 0 && (
              <div className="text-center py-8">
                <p className="text-slate-500 mb-3">No scenarios loaded.</p>
                {apiHealthy && <Button variant="outline" size="sm" onClick={loadScenarios}>Retry Loading Scenarios</Button>}
                {!apiHealthy && <p className="text-xs text-red-400 mt-2">Backend connection required to load scenarios.</p>}
              </div>
            )}

            {!scenariosLoading && scenarios.length > 0 && (
              <>
                <div className="grid md:grid-cols-2 gap-4 mb-6">
                  {scenarios.map(sc => (
                    <div
                      key={sc.id}
                      onClick={() => setSelectedScenarios(prev =>
                        prev.includes(sc.id) ? prev.filter(id => id !== sc.id) : [...prev, sc.id]
                      )}
                      className={`p-4 rounded-xl border-2 cursor-pointer transition-colors ${
                        selectedScenarios.includes(sc.id) ? 'border-blue-500 bg-blue-50' : 'border-slate-200 hover:border-blue-300'
                      }`}
                    >
                      <div className="flex items-start justify-between">
                        <h3 className="font-bold text-slate-900 text-sm">{sc.name}</h3>
                        <Checkbox checked={selectedScenarios.includes(sc.id)} />
                      </div>
                      <p className="text-xs text-slate-500 mt-1">{sc.description}</p>
                      <div className="flex flex-wrap gap-1 mt-2">
                        {sc.required_evidence.map((e: string) => (
                          <Badge key={e} variant="outline" className="text-xs">{e}</Badge>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
                {selectedScenarios.length > 0 && (
                  <p className="mb-4 text-sm text-emerald-600 font-medium">✓ {selectedScenarios.length} scenario(s) selected</p>
                )}
              </>
            )}

            <p className="mb-3 text-right text-xs text-slate-500">Your assessment is processed for this decision session and is not permanently stored.</p>
            <div className="flex justify-between">
              <Button variant="outline" onClick={() => setStep(2)}>← Back</Button>
              <Button
                onClick={handleAssess}
                disabled={selectedScenarios.length === 0 || loading || !apiHealthy}
                className="disabled:opacity-50"
              >
                {loading ? '⟳ Running Assessment...' : '▶ Run Assessment'}
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
