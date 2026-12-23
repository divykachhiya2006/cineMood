import { useContext } from 'react'
import { Shuffle, Layers } from 'lucide-react'
import { DiscoveryContext } from '../lib/discovery'
import type { RecommendationItem } from '../lib/types'

export function DiscoveryActions({ movie }: { movie: RecommendationItem }) {
  const actions = useContext(DiscoveryContext)
  if (!actions) return null
  return (
    <div className="discovery-actions">
      <button
        type="button"
        aria-label={'More like this · ' + movie.title}
        disabled={!!actions.pending}
        onClick={() => actions.similar(movie)}
      >
        <Layers size={15} aria-hidden="true" /> More like this
      </button>
      {actions.replace && (
        <button
          type="button"
          aria-label={'Replace ' + movie.title}
          disabled={!!actions.pending}
          onClick={() => actions.replace?.(movie)}
        >
          <Shuffle size={15} aria-hidden="true" />
          {actions.pending === movie.id ? 'Replacing…' : 'Replace'}
        </button>
      )}
      {actions.message?.id === movie.id && (
        <span role="status">{actions.message.text}</span>
      )}
    </div>
  )
}
