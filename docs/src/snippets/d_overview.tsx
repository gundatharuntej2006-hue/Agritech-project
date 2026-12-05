// frontend/src/pages/Overview.tsx -- the one-screen summary; every value comes from the API
import { useEffect, useState } from "react";
import { api } from "../api";

const pct = (x: number | null) => (x == null ? "-" : `${(100 * x).toFixed(1)}%`);

export default function Overview() {
  const [m, setM] = useState<any>(null), [ins, setIns] = useState<any>(null), [err, setErr] = useState("");
  useEffect(() => {
    api.summary().then(setM).catch(e => setErr(String(e)));
    api.insights().then(setIns).catch(() => setIns(null));   // 404 = insights pending
  }, []);
  if (err) return <p role="alert">{err}</p>;
  if (!m) return <p>Loading...</p>;
  const t = m.test;
  return (<section>
    <div className="tiles">
      <div className="tile"><b>{pct(t.skill)}</b><span>skill vs trend-only
        (95% CI {pct(t.skill_ci_district[0])} to {pct(t.skill_ci_district[1])})</span></div>
      <div className="tile"><b>{t.rows?.toLocaleString()}</b><span>hold-out seasons (2016-2020)</span></div>
      <div className="tile"><b>{m.data.districts}</b><span>districts, {m.data.crops} crops</span></div>
    </div>
    <h2>Most exposed districts (+2 °C, rain -20%)</h2>
    {ins ? <table><thead><tr><th>District</th><th>State</th><th>Impact</th><th>Main crop</th></tr></thead>
      <tbody>{ins.top_vulnerable.slice(0, 5).map((d: any) => <tr key={d.state + d.district}>
        <td>{d.district}</td><td>{d.state}</td><td>{d.impact_pct.toFixed(1)}%</td><td>{d.main_crop}</td></tr>)}
      </tbody></table> : <p>Climate insights pending.</p>}
  </section>);
}
