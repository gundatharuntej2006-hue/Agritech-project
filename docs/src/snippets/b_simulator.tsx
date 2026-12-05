// frontend/src/pages/Simulator.tsx (core of the page; selectors omitted for brevity)
import { useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, LabelList } from "recharts";
import { api, SimIn, SimOut } from "../api";

export default function Simulator({ sel }: { sel: Omit<SimIn, "temp_delta_c" | "rain_delta_pct"> }) {
  const [dt, setDt] = useState(0), [dp, setDp] = useState(0);
  const [out, setOut] = useState<SimOut | null>(null), [err, setErr] = useState("");
  const run = () => api.simulate({ ...sel, temp_delta_c: dt, rain_delta_pct: dp })
    .then(o => { setOut(o); setErr(""); }).catch(e => setErr(String(e)));
  const data = out ? [{ k: "Trend", v: out.y_trend }, { k: "Estimate", v: out.y_hat },
                      { k: "Actual", v: out.actual }] : [];
  return (<section>
    <label>Temperature change: {dt} °C
      <input type="range" min={-3} max={3} step={0.5} value={dt} onChange={e => setDt(+e.target.value)} /></label>
    <label>Rainfall change: {dp} %
      <input type="range" min={-50} max={50} step={5} value={dp} onChange={e => setDp(+e.target.value)} /></label>
    <button onClick={run}>Simulate</button>
    {err && <p role="alert">{err}</p>}
    {out && <>
      {out.confidence === "low" && <p className="lowconf">Outside the training range - treat with caution.</p>}
      <BarChart width={420} height={220} data={data}>
        <XAxis dataKey="k" /><YAxis unit=" t/ha" /><Tooltip />
        <Bar dataKey="v"><LabelList dataKey="v" position="top" formatter={(v: number) => v.toFixed(2)} /></Bar>
      </BarChart></>}
  </section>);
}
