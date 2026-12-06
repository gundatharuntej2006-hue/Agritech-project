import { useCallback, useState } from 'react'
import { api } from '../api'
import type { Location } from '../api'
import { useRequest } from '../data'

export function Select({ label, value, options, onChange }: {
  label: string
  value: string
  options: readonly (string | number)[]
  onChange: (value: string) => void
}) {
  return <label className="field">
    {label}
    <select value={value} disabled={!options.length} onChange={event => onChange(event.target.value)}>
      <option value="">Select {label.toLowerCase()}</option>
      {options.map(option => <option key={option} value={option}>{option}</option>)}
    </select>
  </label>
}

export function LocationFields({ canRead, extra, onSubmit, button }: {
  canRead: boolean
  extra: 'crop' | 'year'
  onSubmit: (location: Location, value: string) => void
  button: string
}) {
  const options = useRequest(canRead ? api.options : null)
  const [state, setState] = useState('')
  const [district, setDistrict] = useState('')
  const [season, setSeason] = useState('')
  const [extraValue, setExtraValue] = useState('')
  const loadDistricts = useCallback((signal: AbortSignal) => api.districts(state, signal), [state])
  const districts = useRequest(state && canRead ? loadDistricts : null)

  if (options.state === 'idle') return <p className="notice">Selections appear when the model API is available.</p>
  if (options.state === 'loading') return <p role="status">Loading available selections…</p>
  if (options.state === 'error') return <p role="alert">{options.error.message}</p>
  if (options.state !== 'ready') return null
  return <form className="card filter-form" onSubmit={event => { event.preventDefault(); onSubmit({ state, district, season }, extraValue) }}>
    <div className="filter-grid">
      <Select label="State" value={state} options={options.data.states} onChange={value => { setState(value); setDistrict('') }} />
      <Select label="District" value={district} options={districts.state === 'ready' ? districts.data : []} onChange={setDistrict} />
      <Select label="Season" value={season} options={options.data.seasons} onChange={setSeason} />
      <Select label={extra === 'crop' ? 'Crop' : 'Year'} value={extraValue} options={extra === 'crop' ? options.data.crops : options.data.years} onChange={setExtraValue} />
    </div>
    {districts.state === 'loading' && <p role="status">Loading districts…</p>}
    {districts.state === 'error' && <p role="alert">{districts.error.message}</p>}
    <button className="primary" disabled={!state || !district || !season || !extraValue}>{button}</button>
  </form>
}
