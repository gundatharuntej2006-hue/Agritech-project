import { useEffect, useState } from 'react'
import { ApiError } from './api'

type Result<T> =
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
export const percent = (value: number | null) => value == null ? '—' : `${value.toFixed(1)}%`
export const skill = (value: number | null) => percent(value == null ? null : value * 100)
export const yieldValue = (value: number | null) => value == null ? '—' : value.toFixed(2)
