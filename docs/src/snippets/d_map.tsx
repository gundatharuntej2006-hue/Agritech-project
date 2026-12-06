// frontend/src/pages/ClimateRisk.tsx -- India district map coloured by vulnerability (npm install d3-geo d3-scale)
import { useEffect, useState } from "react";
import { geoMercator, geoPath } from "d3-geo";
import { scaleDiverging } from "d3-scale";
import { interpolateRdBu } from "d3-scale-chromatic";
import { api } from "../api";

export default function ClimateRisk() {
  const [geo, setGeo] = useState<any>(null), [rank, setRank] = useState<any[]>([]);
  const [hover, setHover] = useState<any>(null);
  useEffect(() => {
    fetch("/districts.geojson").then(r => r.json()).then(setGeo);   // copied from artifacts/insights at build
    api.vulnerability(15).then(setRank);
  }, []);
  if (!geo) return <p>Loading map...</p>;
  const proj = geoMercator().fitSize([520, 600], geo), path = geoPath(proj);
  const vals = geo.features.map((f: any) => f.properties.impact_pct).filter((v: any) => v != null);
  const lim = Math.max(...vals.map(Math.abs));                       // symmetric: 0 is always white
  const color = scaleDiverging(interpolateRdBu).domain([-lim, 0, lim]);
  return (<section className="risk">
    <svg width={520} height={600} role="img" aria-label="District vulnerability map">
      {geo.features.map((f: any, i: number) => {
        const v = f.properties.impact_pct;
        return <path key={i} d={path(f) ?? ""} fill={v == null ? "#ddd" : color(v)} stroke="#fff" strokeWidth={0.3}
          onMouseEnter={() => setHover(f.properties)} onMouseLeave={() => setHover(null)} />;
      })}
    </svg>
    <aside>
      {hover ? <p><b>{hover.district}</b>, {hover.state}<br />
        Impact: {hover.impact_pct == null ? "no reliable crops" : `${hover.impact_pct.toFixed(1)}%`}</p>
        : <p>Hover a district. Grey = no reliable estimate.</p>}
      <p className="small">Model sensitivity to +2 °C and 20% less rain, not a forecast.</p>
      <ol>{rank.map(d => <li key={d.state + d.district}>{d.district} ({d.state}): {d.impact_pct.toFixed(1)}%</li>)}</ol>
    </aside>
  </section>);
}
