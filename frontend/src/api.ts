const base = (import.meta.env.VITE_API ?? 'http://localhost:8000/api').replace(/\/+$/, '')

export type ModelStatus = {
  status: 'trained' | 'demo' | 'training_required' | 'error'
  detail: string
  version?: string | null
  insights: 'ready' | 'pending'
}

export type Options = { states: string[]; crops: string[]; seasons: string[]; years: number[] }
export type Selection = { state: string; district: string; crop: string; season: string; year: number }
export type SimulationInput = Selection & { temp_delta_c: number; rain_delta_pct: number }
export type Simulation = {
  y_trend: number | null
  y_hat: number | null
  actual: number | null
  a_hat: number | null
  confidence: 'low' | 'normal'
  is_demo: boolean
}
export type Interval = [number | null, number | null]
export type ResearchSummary = {
  is_demo?: boolean
  years?: { end: number; train_end: number }
  test: { skill: number | null; skill_ci_district: Interval; rows: number | null }
  data: { districts: number | null; crops: number | null }
}
export type Vulnerability = { state: string; district: string; main_crop: string | null; impact_pct: number | null }
export type Insights = { is_demo: boolean; top_vulnerable: Vulnerability[] }
export type Scenario = { crop: string; season: string; scenario: string; impact_pct: number | null; reliable: boolean }
export type Feature = { unit: string; group: string; description: string; min: number | null; max: number | null }

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message)
    this.name = 'ApiError'
  }
}

async function request<T>(path: string, signal: AbortSignal, body?: SimulationInput): Promise<T> {
  const response = await fetch(base + path, {
    signal,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    method: body ? 'POST' : 'GET',
    body: body ? JSON.stringify(body) : undefined,
  })
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    const detail = payload?.detail
    const message = typeof detail === 'string' ? detail : detail?.detail
    throw new ApiError(response.status, typeof message === 'string' ? message : `Request failed (HTTP ${response.status}).`)
  }
  return response.json()
}

export const api = {
  status: (signal: AbortSignal) => request<ModelStatus>('/model/status', signal),
  options: (signal: AbortSignal) => request<Options>('/meta/options', signal),
  districts: async (state: string, signal: AbortSignal) => {
    const data = await request<string[] | { districts: string[] }>(
      '/meta/districts?' + new URLSearchParams({ state }), signal,
    )
    return Array.isArray(data) ? data : data.districts
  },
  summary: (signal: AbortSignal) => request<ResearchSummary>('/research/summary', signal),
  insights: (signal: AbortSignal) => request<Insights>('/insights/summary', signal),
  scenarios: (state: string, district: string, signal: AbortSignal) =>
    request<Scenario[]>('/insights/scenarios?' + new URLSearchParams({ state_name: state, district }), signal),
  simulate: (body: SimulationInput, signal: AbortSignal) => request<Simulation>('/simulate', signal, body),
  features: (signal: AbortSignal) => request<Record<string, Feature>>('/meta/features', signal),
}
