const API_BASE = import.meta.env.VITE_API_URL || '/api'
import type { CaseStudy } from '../types/case-study'

interface ApiError {
  detail?: string
  message?: string
}

export type ApiErrorType = 'network' | 'cors' | 'timeout' | 'http' | 'parse' | 'unknown'

export interface ApiErrorInfo {
  type: ApiErrorType
  message: string
  statusCode?: number
}

function classifyError(err: any, statusCode?: number): ApiErrorInfo {
  const msg = err?.message || String(err)

  if (statusCode && statusCode >= 400) {
    return { type: 'http', message: msg, statusCode }
  }

  if (msg.includes('CORS') || msg.includes('cors') || msg.includes('Failed to fetch')) {
    // CORS errors appear as network errors in fetch
    return { type: 'cors', message: 'CORS error: backend may not allow this origin. Check CORS_ALLOWED_ORIGINS.' }
  }

  if (msg.includes('timeout') || msg.includes('timed out')) {
    return { type: 'timeout', message: 'Request timed out. The backend may be slow or unavailable.' }
  }

  if (msg.includes('JSON') || msg.includes('parse')) {
    return { type: 'parse', message: 'Malformed API response. The backend may not be running or returned non-JSON.' }
  }

  if (msg.includes('Cannot connect') || msg.includes('fetch') || msg.includes('NetworkError')) {
    return { type: 'network', message: `Cannot connect to decision service at ${API_BASE}. Please check that the backend is running.` }
  }

  return { type: 'unknown', message: msg }
}

async function fetchJson<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${path}`
  let res: Response
  try {
    res = await fetch(url, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
  } catch (networkErr: any) {
    const errInfo = classifyError(networkErr)
    throw new Error(errInfo.message)
  }

  if (!res.ok) {
    let err: ApiError = {}
    try { err = await res.json() as ApiError } catch { /* ignore */ }
    const errInfo = classifyError({ message: err.detail || err.message }, res.status)
    throw new Error(errInfo.message)
  }

  // Try to parse JSON
  try {
    return await res.json()
  } catch (parseErr) {
    const errInfo = classifyError(parseErr)
    throw new Error(errInfo.message)
  }
}

export interface HealthStatus {
  status: string
  version?: string
}

export const api = {
  health: (): Promise<HealthStatus> => fetchJson('/health'),
  scenarios: () => fetchJson<{ scenarios: any[] }>('/scenarios'),
  strategies: () => fetchJson<{ strategies: any[] }>('/strategies'),
  caseStudy: (caseId: string): Promise<CaseStudy> => fetchJson(`/case-studies/${caseId}`),
  assess: (body: any) => fetchJson<any>('/assess', { method: 'POST', body: JSON.stringify(body) }),
}

// Standalone health check that returns detailed status without throwing
export async function checkHealth(): Promise<{
  ok: boolean
  status: string
  error?: string
  errorType?: ApiErrorType
}> {
  try {
    const controller = new AbortController()
    const timeoutId = setTimeout(() => controller.abort(), 8000)
    const res = await fetch(`${API_BASE}/health`, {
      headers: { 'Content-Type': 'application/json' },
      signal: controller.signal,
    })
    clearTimeout(timeoutId)

    if (!res.ok) {
      return { ok: false, status: 'error', error: `HTTP ${res.status}`, errorType: 'http' }
    }
    const data = await res.json()
    return { ok: true, status: data.status || 'ok' }
  } catch (e: any) {
    if (e.name === 'AbortError') {
      return { ok: false, status: 'timeout', error: 'Connection timed out', errorType: 'timeout' }
    }
    const info = classifyError(e)
    return { ok: false, status: info.type, error: info.message, errorType: info.type }
  }
}
