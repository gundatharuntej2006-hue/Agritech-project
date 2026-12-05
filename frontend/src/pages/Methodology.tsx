import { api } from '../api'
import { useRequest } from '../data'

export default function Methodology({ canRead }: { canRead: boolean }) {
  const features = useRequest(canRead ? api.features : null)
  return <>
    <div className="page-heading"><h1>Methodology</h1><p>How crop observations and daily weather become seasonal yield estimates.</p></div>
    <section className="card">
      <h2>From source data to evaluation</h2>
      <ol className="pipeline">
        <li><strong>Match observations</strong><p>Join district crop yields from India’s Directorate of Economics and Statistics to NASA POWER weather through district boundaries.</p></li>
        <li><strong>Summarise each season</strong><p>Build heat, rainfall and other seasonal features, with departures from training-period normals.</p></li>
        <li><strong>Fit the yield trend</strong><p>Use earlier observations in each district, crop and season to estimate its historical trend.</p></li>
        <li><strong>Evaluate weather skill</strong><p>Model deviations from the trend and compare with the trend-only baseline on held-out observations.</p></li>
      </ol>
    </section>
    <section className="section card">
      <h2>Weather features</h2>
      {features.state === 'idle' && <p className="muted">Feature metadata appears when the model API is available.</p>}
      {features.state === 'loading' && <p role="status">Loading feature metadata…</p>}
      {features.state === 'error' && <p role="alert">Feature metadata is unavailable. {features.error.message}</p>}
      {features.state === 'ready' && <div className="table-scroll"><table>
        <thead><tr><th scope="col">Feature</th><th scope="col">Group</th><th scope="col">Unit</th><th scope="col">Description</th><th scope="col">Training range</th></tr></thead>
        <tbody>{Object.entries(features.data).map(([name, feature]) => <tr key={name}>
          <th scope="row">{name}</th><td>{feature.group}</td><td>{feature.unit}</td><td>{feature.description}</td>
          <td>{feature.min ?? '—'} to {feature.max ?? '—'}</td>
        </tr>)}</tbody>
      </table></div>}
    </section>
    <section className="section card"><h2>Interpretation</h2><p>The model estimates yield sensitivity to weather. Crop management, pests and irrigation can also affect observed yields. Scenario results describe sensitivity and should be interpreted cautiously outside the training range.</p></section>
  </>
}
