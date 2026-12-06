import { Link } from 'react-router-dom'
import { api } from '../api'
import { count, isPending, skill, useRequest } from '../data'
import { VulnerabilityTable } from '../components/VulnerabilityTable'

export default function Overview({ canRead }: { canRead: boolean }) {
  const model = useRequest(canRead ? api.summary : null)
  const insights = useRequest(canRead ? api.insights : null)
  return <>
    <section className="hero">
      <div className="hero-copy">
        <p className="eyebrow">Agriculture &amp; climate research</p>
        <h1>Weather &amp; crop yields in India</h1>
        <p>Explore how seasonal heat and rainfall affect district crop yields, and how much weather improves estimates beyond a historical yield trend.</p>
        <Link className="primary" to="/simulator">Open the weather simulator <span aria-hidden="true">↗</span></Link>
      </div>
    </section>

    <section className="section" aria-labelledby="model-performance">
      <h2 id="model-performance">Model performance</h2>
      {model.state === 'loading' && <p role="status">Loading model results…</p>}
      {model.state === 'idle' && <p className="muted">Model results appear when a trained or demo API is available.</p>}
      {model.state === 'error' && <p role="alert">Model results are unavailable. {model.error.message}</p>}
      {model.state === 'ready' && <div className="metrics">
        <article className="card metric">
          <h3>Skill vs trend-only</h3><strong>{skill(model.data.test.skill)}</strong>
          <p>95% confidence interval {skill(model.data.test.skill_ci_district[0])} to {skill(model.data.test.skill_ci_district[1])}</p>
        </article>
        <article className="card metric">
          <h3>Hold-out observations</h3><strong>{count(model.data.test.rows)}</strong>
          {model.data.years && <p>{model.data.years.train_end + 1}–{model.data.years.end} evaluation period</p>}
        </article>
        <article className="card metric">
          <h3>Districts covered</h3><strong>{count(model.data.data.districts)}</strong>
          <p>{count(model.data.data.crops)} crops in the analysed panel</p>
        </article>
      </div>}
    </section>

    <section className="section card" aria-labelledby="exposure">
      <h2 id="exposure">Most exposed districts</h2>
      <p className="muted">Estimated yield sensitivity under +2 °C and 20% less rainfall.</p>
      {insights.state === 'loading' && <p role="status">Loading climate insights…</p>}
      {(insights.state === 'idle' || (insights.state === 'error' && isPending(insights.error))) && <p className="notice">Climate insights pending.</p>}
      {insights.state === 'error' && !isPending(insights.error) && <p role="alert">Climate insights are unavailable. {insights.error.message}</p>}
      {insights.state === 'ready' && <>
        {insights.data.is_demo && <p className="notice warning">Demo climate insights.</p>}
        <VulnerabilityTable districts={insights.data.top_vulnerable.slice(0, 5)} />
      </>}
    </section>
  </>
}
