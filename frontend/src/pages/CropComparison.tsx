import { useCallback, useState } from 'react'
import { api } from '../api'
import type { Location } from '../api'
import { LocationFields, Select } from '../components/SelectionFields'
import { ResultMessage } from '../components/ResultMessage'
import { LinePlot, SkillTable } from '../components/ResearchCharts'
import { isPending, useRequest, yieldValue } from '../data'

function Curves({ crops }: { crops: string[] }) {
  const [crop, setCrop] = useState('')
  const [feature, setFeature] = useState('')
  const selectedCrop = crops.includes(crop) ? crop : ''
  const load = useCallback((signal: AbortSignal) => api.responseCurves(selectedCrop, signal), [selectedCrop])
  const curves = useRequest(selectedCrop ? load : null)
  const features = useRequest(api.features)
  const names = curves.state === 'ready' ? Object.keys(curves.data) : []
  const shown = names.includes(feature) ? feature : (names[0] ?? '')
  const curve = curves.state === 'ready' ? curves.data[shown] : undefined
  const meta = features.state === 'ready' ? features.data.find(row => row.name === shown) : undefined
  const featureLabel = meta ? `${meta.description}${meta.unit && meta.unit !== '-' ? ` (${meta.unit})` : ''}` : shown
  return <section className="card">
    <h2>Crop response curves</h2>
    <div className="filter-grid">
      <Select label="Response crop" value={selectedCrop} options={crops} onChange={setCrop} />
      <Select label="Response feature" value={shown} options={names} onChange={setFeature} />
    </div>
    {curves.state === 'error' && isPending(curves.error)
      ? <p className="notice">No audited response curve is available for this crop.</p>
      : <ResultMessage result={curves} pending="Loading response curves…" />}
    {curve && <>
      <p className="muted">Estimated yield effect as one feature varies, with the other model inputs held fixed.</p>
      <LinePlot label={`${selectedCrop} response to ${shown}`}
        data={curve.x.map((value, index) => ({ x: value, effect: curve.effect_pct[index] ?? null }))}
        xKey="x" xLabel={featureLabel} unit="%" series={[{ key: 'effect', label: 'Centered yield effect' }]}
        reference={{ value: 0, label: 'Zero effect' }} />
    </>}
  </section>
}

export default function CropComparison({ canRead }: { canRead: boolean }) {
  const [selection, setSelection] = useState<(Location & { year: number }) | null>(null)
  const load = useCallback((signal: AbortSignal) => api.compareCrops(selection!, signal), [selection])
  const comparison = useRequest(canRead && selection ? load : null)
  return <>
    <div className="page-heading"><h1>Crop Comparison</h1><p>Compare yields and hold-out weather skill across crops grown in the same district and season.</p></div>
    <LocationFields canRead={canRead} extra="year" button="Compare crops" onSubmit={(location, year) => setSelection({ ...location, year: Number(year) })} />
    {selection && <div className="section result-stack">
      <h2>{selection.district}, {selection.state} · {selection.season} {selection.year}</h2>
      <ResultMessage result={comparison} pending="Loading crop comparisons…" />
      {comparison.state === 'ready' && (comparison.data.length ? <>
        <section className="card">
          <h2>Hold-out skill by crop</h2>
          <p className="muted">Positive skill indicates an improvement over the historical trend. Intervals come from the project’s hold-out evaluation.</p>
          <SkillTable rows={comparison.data.map(row => ({ ...row, label: row.crop }))} />
        </section>
        <section className="card">
          <h2>Yield by crop</h2>
          <div className="table-scroll"><table>
            <thead><tr><th scope="col">Crop</th><th scope="col">Observed (t/ha)</th><th scope="col">Trend (t/ha)</th><th scope="col">Model (t/ha)</th><th scope="col">Clear hold-out gain</th></tr></thead>
            <tbody>{comparison.data.map(row => <tr key={row.crop}>
              <th scope="row">{row.crop}</th><td>{yieldValue(row.yield_t_ha)}</td><td>{yieldValue(row.y_trend)}</td>
              <td>{yieldValue(row.y_hat)}</td><td>{row.reliable ? 'Yes' : '—'}</td>
            </tr>)}</tbody>
          </table></div>
        </section>
        <Curves crops={comparison.data.map(row => row.crop)} />
      </> : <p className="muted">No crops are available for this district and season.</p>)}
    </div>}
  </>
}
