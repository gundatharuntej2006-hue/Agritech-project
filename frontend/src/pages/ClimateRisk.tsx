import { api } from '../api'
import DistrictMap from '../components/DistrictMap'
import { ResultMessage } from '../components/ResultMessage'
import { VulnerabilityTable } from '../components/VulnerabilityTable'
import { interval, isPending, percent, skill, useRequest } from '../data'

export default function ClimateRisk({ ready }: { ready: boolean }) {
  const insights = useRequest(ready ? api.insights : null)
  const ranking = useRequest(ready ? api.vulnerability : null)
  const pending = !ready || (insights.state === 'error' && isPending(insights.error))
  const drought = insights.state === 'ready' ? insights.data.drought : undefined
  return <>
    <div className="page-heading"><h1>Climate Risk</h1><p>Inspect modeled yield sensitivity to changes in temperature and rainfall.</p></div>
    {pending ? <p className="notice">Climate insights pending.</p> : <div className="result-stack">
      <ResultMessage result={insights} pending="Loading climate insights…" />
      <ResultMessage result={ranking} pending="Loading district estimates…" />
      {insights.state === 'ready' && insights.data.is_demo && <p className="notice warning">Demo climate insights.</p>}
      {ranking.state === 'ready' && <>
        <DistrictMap ranking={ranking.data} />
        <section className="card"><h2>Most exposed districts</h2><VulnerabilityTable districts={ranking.data.slice(0, 15)} /></section>
      </>}
      {insights.state === 'ready' && !!insights.data.scenarios?.length && <section className="card">
        <h2>Weather scenarios</h2>
        <div className="table-scroll"><table>
          <thead><tr><th scope="col">Temperature shift</th><th scope="col">Rainfall shift</th><th scope="col">Median yield impact</th><th scope="col">Mean share outside training range</th></tr></thead>
          <tbody>{insights.data.scenarios.map(row => <tr key={row.name}>
            <th scope="row">{row.temp_delta_c} °C</th><td>{row.rain_delta_pct}%</td><td>{percent(row.median_impact_pct, 2)}</td>
            <td>{percent(row.share_out_of_range == null ? null : row.share_out_of_range * 100, 2)}</td>
          </tr>)}</tbody>
        </table></div>
      </section>}
      {drought && <section className="card"><h2>Drought-year evaluation</h2>
        <p>Kharif drought years: {drought.years.join(', ')}.</p>
        <ul>
          <li>Drought-year skill {skill(drought.skill_drought)} · 95% CI {interval(drought.ci_drought)}</li>
          <li>Other-year skill {skill(drought.skill_normal)} · 95% CI {interval(drought.ci_normal)}</li>
          <li>Share of observed shortfalls detected {percent(drought.shortfall_hit_rate == null ? null : 100 * drought.shortfall_hit_rate)}</li>
        </ul>
      </section>}
    </div>}
  </>
}
