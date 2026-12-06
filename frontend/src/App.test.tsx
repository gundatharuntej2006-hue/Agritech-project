import '@testing-library/jest-dom/vitest'
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'
import { api, ApiError } from './api'
import type { ModelStatus } from './api'

vi.mock('./components/YieldChart', () => ({ default: () => <div /> }))

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

function renderApp(path = '/') {
  render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>)
}

function mockStatus(status: ModelStatus['status']) {
  vi.spyOn(api, 'status').mockResolvedValue({ status, detail: '', insights: 'pending' })
}

test.each([
  ['demo', /demo data/i],
  ['training_required', /training is required/i],
  ['error', /could not load/i],
] as const)('shows the model banner for %s', async (status, message) => {
  mockStatus(status)
  const summary = vi.spyOn(api, 'summary').mockResolvedValue({
    test: { rows: null, skill: null, skill_ci_district: [null, null] },
    data: { districts: null, crops: null },
  })
  vi.spyOn(api, 'insights').mockRejectedValue(new ApiError(404, 'Pending'))
  renderApp()
  expect(await screen.findByRole('alert')).toHaveTextContent(message)
  if (status !== 'demo') expect(summary).not.toHaveBeenCalled()
})

test('renders trained metrics and handles pending climate insights', async () => {
  mockStatus('trained')
  vi.spyOn(api, 'summary').mockResolvedValue({
    test: { rows: 1500, skill: 0.03, skill_ci_district: [-0.01, 0.05] },
    data: { districts: 10, crops: 2 },
  })
  vi.spyOn(api, 'insights').mockRejectedValue(new ApiError(404, 'Pending'))
  renderApp()
  expect(await screen.findByText('3.00%')).toBeVisible()
  expect(screen.getByText(/confidence interval -1.00% to 5.00%/i)).toBeVisible()
  expect(await screen.findByText('Climate insights pending.')).toBeVisible()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  expect(screen.queryByRole('link', { name: 'Climate Risk' })).not.toBeInTheDocument()
})

test('keeps the direct Climate Risk route available in a pending state', async () => {
  mockStatus('trained')
  const ranking = vi.spyOn(api, 'vulnerability')
  renderApp('/risk')
  expect(await screen.findByRole('heading', { name: 'Climate Risk' })).toBeVisible()
  expect(screen.getByText('Climate insights pending.')).toBeVisible()
  expect(ranking).not.toHaveBeenCalled()
})

test('retries an unreachable API without reloading the page', async () => {
  const status = vi.spyOn(api, 'status')
    .mockRejectedValueOnce(new TypeError('Failed to fetch'))
    .mockResolvedValue({ status: 'training_required', insights: 'pending', detail: '' })
  renderApp()
  expect(await screen.findByRole('alert')).toHaveTextContent('The model API is unavailable')
  fireEvent.click(screen.getByRole('button', { name: 'Retry connection' }))
  await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Model training is required'))
  expect(status).toHaveBeenCalledTimes(2)
})

test('renders weather feature names from the API list', async () => {
  mockStatus('trained')
  vi.spyOn(api, 'features').mockResolvedValue([
    { name: 'p_tot', unit: 'mm', group: 'water', description: 'Seasonal rainfall', min: 0, max: 1800 },
    { name: 't_max', unit: '°C', group: 'heat', description: 'Mean daily maximum temperature', min: null, max: 45 },
  ])
  renderApp('/method')
  await screen.findByRole('columnheader', { name: 'Training range' })
  const rainfall = screen.getByRole('rowheader', { name: 'p_tot' }).closest('tr')!
  expect(within(rainfall).getByRole('cell', { name: '0 to 1800' })).toBeVisible()
  const heat = screen.getByRole('rowheader', { name: 't_max' }).closest('tr')!
  expect(within(heat).getByRole('cell', { name: '— to 45' })).toBeVisible()
})

test('shows the published IMD and monthly definitions while the API is unavailable', async () => {
  vi.spyOn(api, 'status').mockRejectedValue(new TypeError('Failed to fetch'))
  renderApp('/method')
  expect(await screen.findByRole('alert')).toHaveTextContent('The model API is unavailable')
  const feature = screen.getByRole('rowheader', { name: 'imd_tx_m5_anom' }).closest('tr')!
  expect(within(feature).getByRole('cell', { name: '°C' })).toBeVisible()
  expect(within(feature).getByRole('cell', { name: 'Month 5 of season: Tmax departure from normal' })).toBeVisible()
  expect(screen.queryByRole('columnheader', { name: 'Training range' })).not.toBeInTheDocument()
})

test('reloads districts, submits weather changes, and handles a simulator error', async () => {
  mockStatus('trained')
  vi.spyOn(api, 'options').mockResolvedValue({
    states: ['Karnataka', 'Punjab'], crops: ['Rice'], seasons: ['Kharif'], years: [2018],
  })
  const districts = vi.spyOn(api, 'districts').mockImplementation(
    async state => state === 'Karnataka' ? ['Belagavi'] : ['Ludhiana'],
  )
  vi.spyOn(api, 'scenarios').mockRejectedValue(new ApiError(404, 'Pending'))
  const simulate = vi.spyOn(api, 'simulate')
    .mockResolvedValueOnce({ y_trend: 2, y_hat: 1.8, actual: 1.7, a_hat: -0.105, confidence: 'low', is_demo: false })
    .mockRejectedValueOnce(new ApiError(404, 'No data for this selection'))

  renderApp('/simulator')
  const state = await screen.findByRole('combobox', { name: 'State' })
  const district = screen.getByRole('combobox', { name: 'District' })
  fireEvent.change(state, { target: { value: 'Karnataka' } })
  await within(district).findByRole('option', { name: 'Belagavi' })
  fireEvent.change(district, { target: { value: 'Belagavi' } })
  fireEvent.change(state, { target: { value: 'Punjab' } })
  expect(district).toHaveValue('')
  await within(district).findByRole('option', { name: 'Ludhiana' })
  expect(districts.mock.calls.map(([name]) => name)).toEqual(['Karnataka', 'Punjab'])
  fireEvent.change(district, { target: { value: 'Ludhiana' } })
  fireEvent.change(screen.getByRole('combobox', { name: 'Crop' }), { target: { value: 'Rice' } })
  fireEvent.change(screen.getByRole('combobox', { name: 'Season' }), { target: { value: 'Kharif' } })
  fireEvent.change(screen.getByRole('combobox', { name: 'Year' }), { target: { value: '2018' } })
  fireEvent.change(screen.getByRole('slider', { name: 'Temperature change' }), { target: { value: '2' } })
  fireEvent.change(screen.getByRole('slider', { name: 'Rainfall change' }), { target: { value: '-20' } })
  const button = screen.getByRole('button', { name: 'Simulate' })
  fireEvent.click(button)
  expect(await screen.findByRole('alert')).toHaveTextContent('Outside the training range')
  expect(simulate.mock.calls[0][0]).toEqual({
    state: 'Punjab', district: 'Ludhiana', crop: 'Rice', season: 'Kharif', year: 2018,
    temp_delta_c: 2, rain_delta_pct: -20,
  })
  expect(screen.getByText('1.80')).toBeVisible()
  fireEvent.click(button)
  expect(await screen.findByRole('alert')).toHaveTextContent('No data for this selection')
  expect(screen.queryByText('1.80')).not.toBeInTheDocument()
})
