import type { ModelStatus } from '../api'

const messages = {
  demo: 'Demo data. Figures shown are placeholders.',
  training_required: 'Model training is required before project results can be displayed.',
  error: 'The API could not load the model artefacts.',
}

export function StatusBanner({ status, error, retry }: {
  status?: ModelStatus
  error?: Error
  retry: () => void
}) {
  if (error) {
    return <div className="notice warning" role="alert">
      <span>The model API is unavailable. {error.message}</span>
      <button className="secondary" onClick={retry}>Retry connection</button>
    </div>
  }
  if (!status || status.status === 'trained') return null
  return <div className="notice warning" role="alert">
    <span>{messages[status.status]} {status.detail}</span>
    {status.status !== 'demo' && <button className="secondary" onClick={retry}>Refresh status</button>}
  </div>
}
