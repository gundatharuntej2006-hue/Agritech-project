import { lazy, Suspense, useCallback, useState } from 'react'
import { Link, NavLink, Route, Routes } from 'react-router-dom'
import { api } from './api'
import { useRequest } from './data'
import { StatusBanner } from './components/StatusBanner'
import Methodology from './pages/Methodology'
import Overview from './pages/Overview'
import Simulator from './pages/Simulator'

const Explorer = lazy(() => import('./pages/Explorer'))
const CropComparison = lazy(() => import('./pages/CropComparison'))
const ResearchLab = lazy(() => import('./pages/ResearchLab'))
const ClimateRisk = lazy(() => import('./pages/ClimateRisk'))

const pages = [
  { path: '/', label: 'Overview' },
  { path: '/simulator', label: 'Weather simulator' },
  { path: '/explorer', label: 'Climate Explorer' },
  { path: '/compare', label: 'Crop Comparison' },
  { path: '/research', label: 'ML Research Lab' },
  { path: '/method', label: 'Methodology' },
]

export default function App() {
  const [statusRequest, setStatusRequest] = useState(() => api.status)
  const status = useRequest(statusRequest)
  const retry = useCallback(() => setStatusRequest(() => (signal: AbortSignal) => api.status(signal)), [])
  const model = status.state === 'ready' ? status.data : undefined
  const canRead = model?.status === 'trained' || model?.status === 'demo'
  const climateReady = canRead && model.insights === 'ready'

  return <>
    <a className="skip-link" href="#main">Skip to main content</a>
    <header className="site-header">
      <div className="header-inner">
        <Link className="brand" to="/">Agri<span>Tech</span></Link>
        <nav aria-label="Main navigation">
          {pages.map(page => <NavLink key={page.path} to={page.path} end>{page.label}</NavLink>)}
          {climateReady && <NavLink to="/risk" end>Climate Risk</NavLink>}
        </nav>
      </div>
    </header>
    <main id="main" tabIndex={-1} className="layout">
      {status.state === 'loading' && <p className="notice" role="status">Checking model status…</p>}
      <StatusBanner status={model} error={status.state === 'error' ? status.error : undefined} retry={retry} />
      <Suspense fallback={<p role="status">Loading page…</p>}>
        <Routes>
          <Route path="/" element={<Overview canRead={canRead} />} />
          <Route path="/simulator" element={<Simulator canRead={canRead} />} />
          <Route path="/explorer" element={<Explorer canRead={canRead} />} />
          <Route path="/compare" element={<CropComparison canRead={canRead} />} />
          <Route path="/research" element={<ResearchLab canRead={canRead} />} />
          <Route path="/method" element={<Methodology canRead={canRead} />} />
          <Route path="/risk" element={<ClimateRisk ready={climateReady} />} />
          <Route path="*" element={<div className="page-heading"><h1>Page unavailable</h1><Link to="/">Return to overview</Link></div>} />
        </Routes>
      </Suspense>
    </main>
  </>
}
