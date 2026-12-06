import { lazy, Suspense, useCallback, useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '../api'
import type { SimulationInput } from '../api'
import { isPending, percent, useRequest, yieldValue } from '../data'
import { Select } from '../components/SelectionFields'

const YieldChart = lazy(() => import('../components/YieldChart'))

function Scenarios({ state, district, crop, season }: { state: string; district: string; crop: string; season: string }) {
  const load = useCallback((signal: AbortSignal) => api.scenarios(state, district, signal), [state, district])
  const scenarios = useRequest(state && district ? load : null)
  const rows = scenarios.state === 'ready'
    ? scenarios.data.filter(row => (!crop || row.crop === crop) && (!season || row.season === season))
    : []

  return <section className="section card">
    <h2>District climate scenarios</h2>
    <p className="muted">Precomputed effects for a typical season in the selected district.</p>
    {scenarios.state === 'idle' && <p>Select a state and district to view scenarios.</p>}
    {scenarios.state === 'loading' && <p role="status">Loading climate scenarios…</p>}
    {scenarios.state === 'error' && (isPending(scenarios.error)
      ? <p className="notice">Climate insights pending.</p>
      : <p role="alert">Climate scenarios are unavailable. {scenarios.error.message}</p>)}
    {scenarios.state === 'ready' && (rows.length ? <div className="table-scroll"><table>
      <thead><tr><th scope="col">Crop</th><th scope="col">Season</th><th scope="col">Scenario</th><th scope="col">Yield impact</th><th scope="col">Reliability</th></tr></thead>
      <tbody>{rows.map(row => <tr key={JSON.stringify([row.crop, row.season, row.scenario])}>
        <th scope="row">{row.crop}</th><td>{row.season}</td><td>{row.scenario}</td>
        <td>{row.reliable ? percent(row.impact_pct) : '—'}</td><td>{row.reliable ? 'Reliable' : 'Out of range'}</td>
      </tr>)}</tbody>
    </table></div> : <p className="muted">No scenario results for this selection.</p>)}
  </section>
}

export default function Simulator({ canRead }: { canRead: boolean }) {
  const options = useRequest(canRead ? api.options : null)
  const [state, setState] = useState('')
  const [district, setDistrict] = useState('')
  const [crop, setCrop] = useState('')
  const [season, setSeason] = useState('')
  const [year, setYear] = useState('')
  const [temperature, setTemperature] = useState(0)
  const [rain, setRain] = useState(0)
  const [submitted, setSubmitted] = useState<SimulationInput | null>(null)
  const loadDistricts = useCallback((signal: AbortSignal) => api.districts(state, signal), [state])
  const districts = useRequest(canRead && state ? loadDistricts : null)
  const run = useCallback((signal: AbortSignal) => api.simulate(submitted!, signal), [submitted])
  const result = useRequest(canRead && submitted ? run : null)
  const validSelection = state && district && crop && season && year && districts.state === 'ready'
  const yields = result.state === 'ready' ? [
    { label: 'Historical trend', value: result.data.y_trend, color: '#8397a5' },
    { label: 'Model estimate', value: result.data.y_hat, color: '#2469a2' },
    { label: 'Observed yield', value: result.data.actual, color: '#387653' },
  ] : []

  function simulate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!validSelection) return
    setSubmitted({ state, district, crop, season, year: Number(year), temp_delta_c: temperature, rain_delta_pct: rain })
  }

  return <>
    <div className="page-heading">
      <h1>Weather impact simulator</h1>
      <p>Change the weather of a past crop season and compare the model estimate with the historical trend and observed yield.</p>
    </div>
    {options.state === 'idle' && <p className="notice">Season choices appear when the model API is available.</p>}
    {options.state === 'loading' && <p role="status">Loading crop and season choices…</p>}
    {options.state === 'error' && <p role="alert">Season choices are unavailable. {options.error.message}</p>}
    {options.state === 'ready' && <div className="simulator-grid">
      <form className="card" onSubmit={simulate} onChange={() => setSubmitted(null)}>
        <h2>Historical season</h2>
        <div className="form-grid">
          <Select label="State" value={state} options={options.data.states} onChange={value => { setState(value); setDistrict('') }} />
          <Select label="District" value={district} options={districts.state === 'ready' ? districts.data : []} onChange={setDistrict} />
          <Select label="Crop" value={crop} options={options.data.crops} onChange={setCrop} />
          <Select label="Season" value={season} options={options.data.seasons} onChange={setSeason} />
          <Select label="Year" value={year} options={options.data.years} onChange={setYear} />
        </div>
        {districts.state === 'loading' && <p role="status">Loading districts…</p>}
        {districts.state === 'error' && <p role="alert">Districts are unavailable. {districts.error.message}</p>}
        {districts.state === 'ready' && !districts.data.length && <p>No districts available in this state.</p>}
        <fieldset>
          <legend>Weather adjustments</legend>
          <div className="field slider">
            <span><label htmlFor="temperature">Temperature change</label><span aria-hidden="true">{temperature} °C</span></span>
            <input id="temperature" type="range" min={-3} max={3} step={0.5} value={temperature} aria-valuetext={`${temperature} degrees Celsius`} onChange={event => setTemperature(Number(event.target.value))} />
          </div>
          <div className="field slider">
            <span><label htmlFor="rainfall">Rainfall change</label><span aria-hidden="true">{rain}%</span></span>
            <input id="rainfall" type="range" min={-50} max={50} step={5} value={rain} aria-valuetext={`${rain} percent`} onChange={event => setRain(Number(event.target.value))} />
          </div>
        </fieldset>
        <button className="primary" disabled={!validSelection || result.state === 'loading'}>Simulate</button>
      </form>

      <section className="card" aria-labelledby="yield-heading">
        <h2 id="yield-heading">Yield comparison</h2>
        {result.state === 'idle' && <p className="muted">Choose a season and run the simulator to compare yields.</p>}
        {result.state === 'loading' && <p role="status">Running simulation…</p>}
        {result.state === 'error' && <p role="alert">Simulation failed. {result.error.message}</p>}
        {result.state === 'ready' && <>
          {result.data.is_demo && <p className="notice warning">Demo simulation result.</p>}
          {result.data.confidence === 'low' && <p className="notice warning" role="alert">Outside the training range. Treat this estimate with caution.</p>}
          {!!result.data.out_of_range?.length && <p className="muted">Outside range: {result.data.out_of_range.join(', ')}.</p>}
          {result.data.crop_reliable === false && <p className="muted">This crop did not show clear hold-out skill above the trend-only baseline.</p>}
          {result.data.change_vs_observed_pct != null && <p>Estimated change from the model’s observed-weather estimate: {percent(result.data.change_vs_observed_pct)}.</p>}
          <dl className="yield-values">{yields.map(row => <div key={row.label}>
            <dt>{row.label}</dt><dd>{yieldValue(row.value)} <small>t/ha</small></dd>
          </div>)}</dl>
          {yields.some(row => row.value != null) && <Suspense fallback={<p role="status">Loading yield chart…</p>}>
            <YieldChart yields={yields} />
          </Suspense>}
        </>}
      </section>
    </div>}
    {canRead && <Scenarios state={state} district={district} crop={crop} season={season} />}
  </>
}
