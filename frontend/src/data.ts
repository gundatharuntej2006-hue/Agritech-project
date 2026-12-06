import { useEffect, useState } from 'react'
import { ApiError } from './api'

export type Result<T> =
  | { state: 'idle' | 'loading' }
  | { state: 'error'; error: Error }
  | { state: 'ready'; data: T }

export function useRequest<T>(load: ((signal: AbortSignal) => Promise<T>) | null): Result<T> {
  const [result, setResult] = useState<{ load: typeof load; value: Result<T> }>()

  useEffect(() => {
    if (!load) return
    const controller = new AbortController()
    load(controller.signal).then(
      data => {
        if (!controller.signal.aborted) setResult({ load, value: { state: 'ready', data } })
      },
      error => {
        if (!controller.signal.aborted) setResult({ load, value: { state: 'error', error } })
      },
    )
    return () => controller.abort()
  }, [load])

  if (!load) return { state: 'idle' }
  return result?.load === load ? result.value : { state: 'loading' }
}

export function isPending(error: Error) {
  return error instanceof ApiError && error.status === 404
}

export const count = (value: number | null) => value == null ? '—' : value.toLocaleString('en-IN')
export function percent(value: number | null, precision = 1) {
  if (value == null) return '—'
  const rounded = Number(value.toFixed(precision))
  return `${rounded.toFixed(precision)}%`
}
export const skill = (value: number | null) => percent(value == null ? null : value * 100, 2)
export const yieldValue = (value: number | null) => value == null ? '—' : value.toFixed(2)
export const interval = (value: [number | null, number | null] | null | undefined) =>
  value?.[0] == null || value[1] == null ? '—' : `${skill(value[0])} to ${skill(value[1])}`
