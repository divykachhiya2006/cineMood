import { useEffect, useState } from 'react'
import { RotateCw } from 'lucide-react'
import { getHealth, getReadiness } from '../lib/api'

export type ApiConnectionStatus =
  'checking' | 'ready' | 'model_unavailable' | 'catalog_unavailable' | 'offline'

interface ApiStatusProps {
  status?: ApiConnectionStatus
  onRetry?: () => void
}

export function ApiStatus({
  status: controlledStatus,
  onRetry,
}: ApiStatusProps) {
  const [internalStatus, setInternalStatus] =
    useState<ApiConnectionStatus>('checking')
  const [attempt, setAttempt] = useState(0)
  const isControlled = controlledStatus !== undefined

  useEffect(() => {
    if (isControlled) return
    const controller = new AbortController()
    Promise.all([getHealth(controller.signal), getReadiness(controller.signal)])
      .then(([, readiness]) => {
        if (controller.signal.aborted) return
        if (!readiness.catalog_available) {
          setInternalStatus('catalog_unavailable')
        } else if (
          !readiness.model_available ||
          !readiness.embeddings_available
        ) {
          setInternalStatus('model_unavailable')
        } else {
          setInternalStatus('ready')
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setInternalStatus('offline')
      })
    return () => controller.abort()
  }, [attempt, isControlled])

  const status = controlledStatus ?? internalStatus

  const label =
    status === 'checking'
      ? 'Connecting…'
      : status === 'ready'
        ? 'Ready'
        : status === 'model_unavailable'
          ? 'Keyword search only'
          : status === 'catalog_unavailable'
            ? 'Catalog unavailable'
            : 'Offline'

  const showRetry =
    status === 'offline' ||
    status === 'catalog_unavailable' ||
    status === 'model_unavailable'

  const handleRetry = () => {
    if (onRetry) {
      onRetry()
      return
    }
    setInternalStatus('checking')
    setAttempt((n) => n + 1)
  }

  return (
    <div className="api-status">
      <span
        role="status"
        aria-label={
          status === 'ready'
            ? 'Recommendation engine ready, semantic mode'
            : undefined
        }
        className={`status-label ${status}`}
      >
        <span className="status-dot" aria-hidden="true" />
        {label}
      </span>
      {showRetry && (
        <button
          type="button"
          className="retry-button"
          onClick={handleRetry}
          aria-label="Retry API connection"
        >
          <RotateCw size={13} aria-hidden="true" /> Retry
        </button>
      )}
    </div>
  )
}
