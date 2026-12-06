import { geoConicConformal, geoPath } from 'd3-geo'
import type { FeatureCollection, MultiPolygon, Polygon } from 'geojson'
import { useMemo, useState } from 'react'
import type { RankedDistrict } from '../api'
import { percent, useRequest } from '../data'
import { ResultMessage } from './ResultMessage'

type District = { state: string; district: string }
type Boundaries = FeatureCollection<Polygon | MultiPolygon, District>
const districtKey = (row: District) => JSON.stringify([row.state, row.district])

async function loadBoundaries(signal: AbortSignal): Promise<Boundaries> {
  const mapUrl = import.meta.env.VITE_DISTRICT_MAP ?? `${import.meta.env.BASE_URL}districts.geojson`
  const response = await fetch(mapUrl, { signal })
  if (!response.ok) throw new Error('District boundaries are unavailable.')
  const geo = await response.json().catch(() => null)
  if (geo?.type !== 'FeatureCollection' || !geo.features?.length) {
    throw new Error('District boundaries are unavailable.')
  }
  return geo
}

function mapPaths(geo: Boundaries) {
  // GeoJSON uses counterclockwise exteriors. D3 expects clockwise exteriors for small polygons.
  const reverse = (polygon: Polygon['coordinates']) => polygon.map(ring => [...ring].reverse())
  const source: Boundaries = {
    ...geo,
    features: geo.features.map(feature => ({
      ...feature,
      geometry: feature.geometry.type === 'Polygon'
        ? { type: 'Polygon', coordinates: reverse(feature.geometry.coordinates) }
        : { type: 'MultiPolygon', coordinates: feature.geometry.coordinates.map(reverse) },
    })),
  }
  const projection = geoConicConformal().parallels([12, 35]).rotate([-80, 0]).fitExtent([[12, 12], [608, 518]], source)
  const path = geoPath(projection)
  return source.features.map(feature => ({ ...feature.properties, key: districtKey(feature.properties), path: path(feature) ?? '' }))
}

function impactColor(value: number | null | undefined, limit: number) {
  if (value == null) return '#d6d9dc'
  const target = value < 0 ? [169, 46, 54] : [33, 102, 172]
  const fraction = limit ? Math.abs(value) / limit : 0
  return `rgb(${target.map(channel => Math.round(255 + fraction * (channel - 255))).join(', ')})`
}

export default function DistrictMap({ ranking }: { ranking: RankedDistrict[] }) {
  const boundaries = useRequest(loadBoundaries)
  const geo = boundaries.state === 'ready' ? boundaries.data : null
  const paths = useMemo(() => geo ? mapPaths(geo) : [], [geo])
  const [selected, setSelected] = useState('')
  const [hover, setHover] = useState('')
  const ranked = new Map(ranking.map(row => [districtKey(row), row]))
  const limit = Math.max(0, ...ranking.map(row => Math.abs(row.impact_pct ?? 0)))
  const active = paths.find(row => row.key === (hover || selected))
  const estimate = active ? ranked.get(active.key) : undefined
  const sorted = [...paths].sort((left, right) => left.state.localeCompare(right.state) || left.district.localeCompare(right.district))

  return <section className="card">
    <h2>District vulnerability map</h2>
    <p className="muted">Area-weighted model sensitivity to +2 °C and 20% less rainfall.</p>
    <ResultMessage result={boundaries} pending="Loading district boundaries…" />
    {paths.length > 0 && <div className="district-layout">
      <div>
        <svg className="district-map" viewBox="0 0 620 530" role="img" aria-label="Map of district yield impact under warming and lower rainfall"
          onPointerLeave={() => setHover('')}>
          {paths.map(row => <path key={row.key} d={row.path} fill={impactColor(ranked.get(row.key)?.impact_pct, limit)}
            stroke={row.key === (hover || selected) ? '#142e25' : '#7d9089'} strokeWidth={row.key === (hover || selected) ? 1.6 : .38}
            onPointerEnter={() => setHover(row.key)} onClick={() => setSelected(row.key)} />)}
        </svg>
        {limit > 0 && <div className="map-legend" aria-label="Symmetric scale for yield impact">
          <span className="map-gradient" />
          <div><span>{percent(-limit)}</span><span>0%</span><span>{percent(limit)}</span></div>
        </div>}
        <p className="map-missing"><span aria-hidden="true" /> No reliable estimate</p>
      </div>
      <div className="district-detail">
        <label className="field">Inspect district
          <select value={selected} onChange={event => { setHover(''); setSelected(event.target.value) }}>
            <option value="">Select a district</option>
            {sorted.map(row => <option key={row.key} value={row.key}>{row.state} · {row.district}</option>)}
          </select>
        </label>
        <div aria-live="polite">
          {active ? <>
            <h3>{active.district}</h3><p className="muted">{active.state}</p>
            {estimate ? <>
              <p><strong>{percent(estimate.impact_pct)}</strong> estimated yield impact</p>
              <p>Rank {estimate.rank} · {estimate.main_crop ?? '—'}</p>
              <p>{percent(estimate.out_of_range_share == null ? null : 100 * estimate.out_of_range_share)} outside the training range</p>
            </> : <p>No reliable estimate for this district.</p>}
          </> : <p className="muted">Hover over the map or choose a district from the list.</p>}
        </div>
      </div>
    </div>}
  </section>
}
