import { useCallback, useState } from 'react'
import { api } from '../api'
import type { Location } from '../api'
import { LocationFields, Select } from '../components/SelectionFields'
import { ResultMessage } from '../components/ResultMessage'
import { LinePlot } from '../components/ResearchCharts'
import { useRequest, yieldValue } from '../data'

export default function Explorer({ canRead }: { canRead: boolean }) {
  const [selection, setSelection] = useState<(Location & { crop: string }) | null>(null)
  const [feature, setFeature] = useState('p_tot')
  const features = useRequest(canRead ? api.features : null)
  // Crop changes affect yield only. Weather is indexed by district and season.
  const { state, district, season } = selection ?? {}
  const loadWeather = useCallback((signal: AbortSignal) =>
    api.weatherHistory({ state: state!, district: district!, season: season! }, signal), [state, district, season])
  const loadYield = useCallback((signal: AbortSignal) => api.yieldHistory(selection!, signal), [selection])
  const weather = useRequest(canRead && selection ? loadWeather : null)
  const yields = useRequest(canRead && selection ? loadYield : null)
  const available = weather.state === 'ready'
    ? Object.keys(weather.data.years[0] ?? {}).filter(name => name !== 'crop_year' && weather.data.years.some(row => row[name] != null))
    : []
  const shown = available.includes(feature) ? feature : (available[0] ?? '')
  const metadata = features.state === 'ready' ? features.data.find(row => row.name === shown) : undefined
  const normal = weather.state === 'ready' ? weather.data.normals[shown] : null

  return <>
    <div className="page-heading"><h1>Climate Explorer</h1><p>Compare seasonal weather with its training-period normal and follow crop yield over time.</p></div>
    <LocationFields canRead={canRead} extra="crop" button="Load history" onSubmit={(location, crop) => setSelection({ ...location, crop })} />
    {selection && <div className="section result-stack">
      <h2>{selection.district}, {selection.state} · {selection.season} · {selection.crop}</h2>
      <section className="card">
        <h2>Seasonal weather</h2>
        <ResultMessage result={weather} pending="Loading weather history…" />
        {weather.state === 'ready' && (shown ? <>
          <div className="inline-filter"><Select label="Weather feature" value={shown} options={available} onChange={setFeature} /></div>
          {metadata && <p className="muted">{metadata.description}</p>}
          {normal != null && <p className="muted">Training-period normal: {normal.toLocaleString('en-IN', { maximumFractionDigits: 2 })} {metadata?.unit}</p>}
          <LinePlot label={`${shown} by crop year`} data={weather.data.years} xKey="crop_year" xLabel="Crop year"
            unit={metadata?.unit === '-' ? '' : metadata?.unit ?? ''} series={[{ key: shown, label: metadata?.description ?? shown }]}
            reference={normal != null ? { value: normal, label: 'Training-period normal' } : undefined} />
          <details><summary>Weather data table</summary><div className="table-scroll"><table>
            <thead><tr><th scope="col">Crop year</th><th scope="col">{shown}</th></tr></thead>
            <tbody>{weather.data.years.map(row => <tr key={row.crop_year}>
              <th scope="row">{row.crop_year}</th><td>{row[shown]?.toLocaleString('en-IN', { maximumFractionDigits: 3 }) ?? '—'}</td>
            </tr>)}</tbody>
          </table></div></details>
        </> : <p className="muted">No weather history for this selection.</p>)}
      </section>
      <section className="card">
        <h2>Observed and trend yield</h2>
        <ResultMessage result={yields} pending="Loading yield history…" />
        {yields.state === 'ready' && (yields.data.length ? <>
          <LinePlot label="Observed and trend yield by crop year" data={yields.data} xKey="crop_year" xLabel="Crop year" unit="t/ha"
            series={[{ key: 'yield_t_ha', label: 'Observed yield' }, { key: 'y_trend', label: 'Historical trend', color: '#6b7c73' }]} />
          <details><summary>Yield data table</summary><div className="table-scroll"><table>
            <thead><tr><th scope="col">Crop year</th><th scope="col">Observed (t/ha)</th><th scope="col">Trend (t/ha)</th></tr></thead>
            <tbody>{yields.data.map(row => <tr key={row.crop_year}><th scope="row">{row.crop_year}</th><td>{yieldValue(row.yield_t_ha)}</td><td>{yieldValue(row.y_trend)}</td></tr>)}</tbody>
          </table></div></details>
        </> : <p className="muted">No yield history for this selection.</p>)}
      </section>
    </div>}
  </>
}
