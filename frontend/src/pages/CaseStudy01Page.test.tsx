// @vitest-environment jsdom
import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import CaseStudy01Page from './CaseStudy01Page'
import type { CaseStudy } from '../types/case-study'

const grades = ['A', 'B', 'C', 'D', 'E'] as const
const matrix = Object.fromEntries(['F1','F2','F3','F4','F5'].map(feature => [feature, { A: .1, B: .2, C: .3, D: .2, E: .1 }]))
const caseStudy: CaseStudy = {
  case_id: 'CASE-01', title: 'Scenario-Sensitive Reuse Grading', status: 'Validated Benchmark', message: 'Same evidence', grades: [...grades],
  component: { component_id: 'PCP-0101', component_type: 'precast_concrete_wall_panel', display_name: 'Recovered Precast Concrete Wall Panel', original_use: 'external_wall', assessment_pathway: 'ex_situ' },
  evidence: {
    F1: { feature_id: 'residual_capacity', name: 'Residual load-bearing capacity', value: 82, unit: '%' },
    F2: { feature_id: 'carbonation_depth', name: 'Carbonation depth', value: 7, unit: 'mm' },
    F3: { feature_id: 'thermal_performance', name: 'Thermal value', value: .32, unit: 'W/m²K' },
    F4: { feature_id: 'fire_resistance', name: 'Fire resistance', value: 110, unit: 'min' },
    F5: { feature_id: 'surface_damage', name: 'Surface damage', value: 12, unit: '%' },
  },
  calculated_results: {
    U1: { scenario_id: 'U1', name: 'Commercial Exterior Wall', interpretation: 'Higher structural and performance requirements.', priors: { A:.15,B:.25,C:.3,D:.2,E:.1 }, likelihood_matrix: matrix, joint_likelihoods: { A:.0012096,B:.038016,C:.00588,D:.00009,E:0 }, evidence:.01146744, posterior: { A:.01582,B:.82878,C:.15383,D:.00157,E:0 }, dominant_grade:'B', dominant_probability:.82878 },
    U2: { scenario_id: 'U2', name: 'Warehouse Interior Wall', interpretation: 'More permissive functional requirements than U1.', priors: { A:.05,B:.2,C:.5,D:.2,E:.05 }, likelihood_matrix: matrix, joint_likelihoods: { A:.063,B:.1323,C:.14112,D:.0144,E:.00008 }, evidence:.103054, posterior: { A:.03057,B:.25676,C:.68468,D:.02795,E:.00004 }, dominant_grade:'C', dominant_probability:.68468 },
  },
}

vi.mock('../lib/api', () => ({ api: { caseStudy: vi.fn(() => Promise.resolve(caseStudy)) } }))

describe('Case Study 01', () => {
  beforeEach(() => sessionStorage.clear())
  afterEach(cleanup)
  it('defaults to one U1 result panel and switches the same panel between scenarios', async () => {
    render(<MemoryRouter><CaseStudy01Page /></MemoryRouter>)
    await screen.findByText('Scenario-Sensitive Reuse Grading')

    const u1 = screen.getByRole('button', { name: /U1 — Commercial Exterior Wall/ })
    const u2 = screen.getByRole('button', { name: /U2 — Warehouse Interior Wall/ })
    expect(u1).toHaveAttribute('aria-pressed', 'true')
    expect(u2).toHaveAttribute('aria-pressed', 'false')
    expect(screen.getAllByTestId('scenario-result')).toHaveLength(1)
    expect(screen.getByText('Grade B — 82.9%')).toBeVisible()
    expect(screen.getByText('Higher structural and performance requirements.')).toBeVisible()
    expect(screen.getByTestId('scenario-interpretation')).toHaveTextContent('stricter commercial exterior-wall requirements favour Grade B')
    expect(screen.getByText('82 %')).toBeVisible()

    fireEvent.click(u2)
    expect(screen.getAllByTestId('scenario-result')).toHaveLength(1)
    expect(screen.queryByText('Grade B — 82.9%')).not.toBeInTheDocument()
    expect(screen.getByText('Grade C — 68.5%')).toBeVisible()
    expect(screen.getByText('More permissive functional requirements than U1.')).toBeVisible()
    expect(screen.getByTestId('scenario-interpretation')).toHaveTextContent('shift the dominant classification to Grade C')
    expect(screen.getByText(/Target reuse scenario: Warehouse Interior Wall/)).toBeVisible()
    expect(screen.getByText('82 %')).toBeVisible()

    fireEvent.click(u1)
    expect(screen.getAllByTestId('scenario-result')).toHaveLength(1)
    expect(screen.getByText('Grade B — 82.9%')).toBeVisible()
    expect(screen.queryByText('Grade C — 68.5%')).not.toBeInTheDocument()
  })
  it('loads the frozen evidence into the existing assessment prefill', async () => {
    render(<MemoryRouter><CaseStudy01Page /></MemoryRouter>)
    fireEvent.click(await screen.findByRole('button', { name: 'Load Case into Assessment' }))
    await waitFor(() => expect(sessionStorage.getItem('assessmentPrefill')).not.toBeNull())
    const prefill = JSON.parse(sessionStorage.getItem('assessmentPrefill')!)
    expect(prefill.notice).toContain('user edits will create a modified simulation')
    expect(prefill.evidence.find((item: { feature_id: string }) => item.feature_id === 'residual_capacity').value).toBe(82)
  })
  it('keeps the selector and single result panel usable at an iPhone-width viewport', async () => {
    Object.defineProperty(window, 'innerWidth', { configurable: true, value: 390 })
    window.dispatchEvent(new Event('resize'))
    render(<MemoryRouter><CaseStudy01Page /></MemoryRouter>)

    await screen.findByText('Scenario-Sensitive Reuse Grading')
    expect(screen.getByRole('group', { name: 'Select target reuse scenario' })).toBeVisible()
    expect(screen.getByRole('button', { name: /U1 — Commercial Exterior Wall/ })).toBeVisible()
    expect(screen.getByRole('button', { name: /U2 — Warehouse Interior Wall/ })).toBeVisible()
    expect(screen.getAllByTestId('scenario-result')).toHaveLength(1)
  })
})
