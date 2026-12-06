import { api } from '../api'
import { LinePlot, SkillTable } from '../components/ResearchCharts'
import { ResultMessage } from '../components/ResultMessage'
import { count, interval, skill, useRequest, yieldValue } from '../data'

const labels: Record<string, string> = {
  series_mean: 'Series mean', identity_only: 'Identity only', identity_weather: 'Identity + weather',
  weather_only: 'Weather only', district: 'District-level model', district_subsampled: 'Subsampled districts',
  state: 'State-level model',
}
const name = (key: string) => labels[key] ?? key.replaceAll('_', ' ')

export default function ResearchLab({ canRead }: { canRead: boolean }) {
  const ablation = useRequest(canRead ? api.ablation : null)
  const crop = useRequest(canRead ? api.perCrop : null)
  const importance = useRequest(canRead ? api.importance : null)
  const spatial = useRequest(canRead ? api.spatial : null)
  return <>
    <div className="page-heading"><h1>ML Research Lab</h1><p>Inspect the hold-out experiments, weather feature groups, and performance when each year is left out.</p></div>
    {!canRead && <p className="notice">Experiment results appear when the model API is available.</p>}
    {canRead && <div className="result-stack">
      <section className="card">
        <h2>Feature-set ablation</h2>
        <p className="muted">Weather skill relative to the trend-only baseline.</p>
        <ResultMessage result={ablation} pending="Loading ablation results…" />
        {ablation.state === 'ready' && <SkillTable rows={ablation.data.ablation.map(row => ({ ...row, label: name(row.set) }))} />}
      </section>
      <section className="card">
        <h2>Direct yield experiment</h2>
        <ResultMessage result={ablation} pending="Loading the direct yield experiment…" />
        {ablation.state === 'ready' && <div className="table-scroll"><table>
          <thead><tr><th scope="col">Model</th><th scope="col">R²</th><th scope="col">MAE (t/ha)</th></tr></thead>
          <tbody>{Object.entries(ablation.data.experiment1).map(([key, value]) => typeof value === 'object' && value &&
            <tr key={key}><th scope="row">{name(key)}</th><td>{yieldValue(value.r2)}</td><td>{yieldValue(value.mae)}</td></tr>)}</tbody>
        </table></div>}
      </section>
      <section className="card">
        <h2>Spatial evaluation</h2>
        <ResultMessage result={spatial} pending="Loading spatial results…" />
        {spatial.state === 'ready' && <div className="table-scroll"><table>
          <thead><tr><th scope="col">Evaluation</th><th scope="col">Training rows</th><th scope="col">Test rows</th><th scope="col">Skill</th><th scope="col">Interval</th></tr></thead>
          <tbody>{Object.entries(spatial.data.spatial).map(([key, row]) => <tr key={key}>
            <th scope="row">{name(key)}</th><td>{count(row.rows_train)}</td><td>{count(row.rows_test)}</td>
            <td>{skill(row.skill ?? row.skill_mean ?? null)}{row.skill_mean != null && ' mean'}</td>
            <td>{row.ci ? `95% CI ${interval(row.ci)}` : row.skill_min != null && row.skill_max != null ? `Range ${skill(row.skill_min)} to ${skill(row.skill_max)}` : '—'}</td>
          </tr>)}</tbody>
        </table></div>}
      </section>
      <section className="card">
        <h2>Leave-one-year-out skill</h2>
        <ResultMessage result={spatial} pending="Loading yearly skill…" />
        {spatial.state === 'ready' && <>
          <p>Overall skill {skill(spatial.data.loyo.skill ?? null)} · 95% CI {interval(spatial.data.loyo.ci)}</p>
          {spatial.data.loyo.per_year?.length ? <LinePlot label="Weather skill by held-out year"
            data={spatial.data.loyo.per_year.map(row => ({ ...row, percent: row.skill == null ? null : 100 * row.skill }))}
            xKey="year" xLabel="Held-out year" unit="%" series={[{ key: 'percent', label: 'Weather skill' }]}
            reference={{ value: 0, label: 'Trend-only baseline' }} /> : <p className="muted">No yearly estimates are available.</p>}
        </>}
      </section>
      <section className="card">
        <h2>Grouped feature importance</h2>
        <ResultMessage result={importance} pending="Loading feature importance…" />
        {importance.state === 'ready' && <div className="table-scroll"><table>
          <thead><tr><th scope="col">Weather feature group</th><th scope="col">Grouped permutation importance</th></tr></thead>
          <tbody>{Object.entries(importance.data).map(([key, value]) =>
            <tr key={key}><th scope="row">{name(key)}</th><td>{value?.toPrecision(4) ?? '—'}</td></tr>)}</tbody>
        </table></div>}
      </section>
      <section className="card">
        <h2>Skill by season and crop</h2>
        <ResultMessage result={crop} pending="Loading skill by crop and season…" />
        {crop.state === 'ready' && <>
          <SkillTable rows={crop.data.per_season.map(row => ({ ...row, label: row.season }))} />
          <details><summary>All evaluated crops</summary><SkillTable rows={crop.data.per_crop.map(row => ({ ...row, label: row.crop }))} /></details>
        </>}
      </section>
    </div>}
  </>
}
