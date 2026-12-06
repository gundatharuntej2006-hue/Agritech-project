import type { Result } from '../data'

export function ResultMessage({ result, pending }: { result: Result<unknown>; pending: string }) {
  if (result.state === 'idle') return null
  if (result.state === 'loading') return <p role="status">{pending}</p>
  if (result.state === 'error') return <p role="alert">{result.error.message}</p>
  return null
}
