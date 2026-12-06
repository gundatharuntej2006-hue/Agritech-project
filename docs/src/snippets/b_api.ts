// frontend/src/api.ts -- one place for every call; types mirror the contract
const BASE = import.meta.env.VITE_API ?? "http://localhost:8000/api";

export type Status = { status: "trained" | "demo" | "training_required" | "error";
  detail: string; version?: string; insights: "ready" | "pending" };
export type SimIn = { state: string; district: string; crop: string; season: string;
  year: number; temp_delta_c: number; rain_delta_pct: number };
export type SimOut = { y_trend: number; y_hat: number; a_hat: number; actual: number;
  confidence: "low" | "normal"; is_demo: boolean };

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(BASE + path, { headers: { "Content-Type": "application/json" }, ...init });
  if (!r.ok) throw new Error(`${r.status}: ${await r.text()}`);
  return r.json();
}

export const api = {
  status: () => call<Status>("/model/status"),
  options: () => call<{ states: string[]; crops: string[]; seasons: string[]; years: number[] }>("/meta/options"),
  simulate: (b: SimIn) => call<SimOut>("/simulate", { method: "POST", body: JSON.stringify(b) }),
  summary: () => call<any>("/research/summary"),
  insights: () => call<any>("/insights/summary"),
  vulnerability: (limit = 50) => call<any[]>(`/insights/vulnerability?limit=${limit}`),
};
