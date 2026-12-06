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
  y_hat_observed?: number | null
  change_vs_observed_pct?: number | null
  out_of_range?: string[]
  crop_reliable?: boolean
}
export type Interval = [number | null, number | null]
export type ResearchSummary = {
  is_demo?: boolean
  years?: { end: number; train_end: number }
  test: { skill: number | null; skill_ci_district: Interval; rows: number | null }
  data: { districts: number | null; crops: number | null }
}
export type Vulnerability = { state: string; district: string; main_crop: string | null; impact_pct: number | null }
export type Insights = {
  is_demo: boolean
  top_vulnerable: Vulnerability[]
  scenarios?: { name: string; temp_delta_c: number; rain_delta_pct: number; median_impact_pct: number | null; share_out_of_range: number | null }[]
  drought?: { years: number[]; skill_drought: number | null; ci_drought: Interval; skill_normal: number | null; ci_normal: Interval; shortfall_hit_rate: number | null }
}
export type Scenario = { crop: string; season: string; scenario: string; impact_pct: number | null; reliable: boolean }
export type Feature = { name: string; unit: string; group: string; description: string; min: number | null; max: number | null }
export type Location = Pick<Selection, 'state' | 'district' | 'season'>
export type YieldYear = { crop_year: number; yield_t_ha: number | null; y_trend: number | null; a: number | null }
export type WeatherHistory = { years: (Record<string, number | null> & { crop_year: number })[]; normals: Record<string, number | null> }
export type SkillRow = { skill: number | null; ci: Interval | null }
export type CropSkill = SkillRow & { crop: string; n: number }
export type ComparisonRow = SkillRow & { crop: string; yield_t_ha: number | null; y_trend: number | null; y_hat: number | null; reliable: boolean }
export type RankedDistrict = Vulnerability & { rank: number; n_crops: number; out_of_range_share: number | null }
export type ResponseCurves = Record<string, { x: number[]; effect_pct: (number | null)[] }>
export type Ablation = {
  ablation: (SkillRow & { set: string })[]
  experiment1: Record<string, number | { r2: number | null; mae: number | null }>
}
export type Spatial = {
  spatial: Record<string, { rows_train: number; rows_test: number; skill?: number; ci?: Interval; skill_mean?: number; skill_min?: number; skill_max?: number }>
  loyo: Partial<SkillRow> & { per_year?: { year: number; n: number; skill: number | null }[] }
}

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
  features: (signal: AbortSignal) => request<Feature[]>('/meta/features', signal),
  yieldHistory: (selection: Location & { crop: string }, signal: AbortSignal) =>
    request<YieldYear[]>(query('/history/yield', selection), signal),
  weatherHistory: (selection: Location, signal: AbortSignal) =>
    request<WeatherHistory>(query('/history/weather', selection), signal),
  compareCrops: (selection: Location & { year: number }, signal: AbortSignal) =>
    request<ComparisonRow[]>(query('/compare/crops', selection), signal),
  responseCurves: (crop: string, signal: AbortSignal) =>
    request<ResponseCurves>(query('/insights/curves', { crop }), signal),
  ablation: (signal: AbortSignal) => request<Ablation>('/research/ablation', signal),
  perCrop: (signal: AbortSignal) => request<{ per_crop: CropSkill[]; per_season: (SkillRow & { season: string; n: number })[] }>('/research/per-crop', signal),
  importance: (signal: AbortSignal) => request<Record<string, number | null>>('/research/importance', signal),
  spatial: (signal: AbortSignal) => request<Spatial>('/research/spatial', signal),
  vulnerability: (signal: AbortSignal) => request<RankedDistrict[]>(query('/insights/vulnerability', { limit: 1000 }), signal),
}

function query(path: string, params: Record<string, string | number>) {
  return path + '?' + new URLSearchParams(Object.entries(params).map(([name, value]) => [name, String(value)]))
}
