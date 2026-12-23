import { useContext } from 'react'
import { Bookmark, BookmarkCheck } from 'lucide-react'
import type { RecommendationItem } from '../lib/types'
import { WatchlistContext } from '../lib/watchlist'

export function SaveButton({
  movie,
  labeled = false,
}: {
  movie: RecommendationItem
  labeled?: boolean
}) {
  const list = useContext(WatchlistContext)
  if (!list) return null
  const saved = list.items.some((item) => item.id === movie.id)
  const Icon = saved ? BookmarkCheck : Bookmark
  const action = saved ? 'Remove from watchlist' : 'Save to watchlist'
  return (
    <button
      type="button"
      className={labeled ? 'save-title labeled' : 'save-title'}
      aria-label={action + ' · ' + movie.title}
      title={action}
      aria-pressed={saved}
      onClick={() => list.toggle(movie)}
    >
      <Icon size={19} aria-hidden="true" />
      {labeled && (saved ? 'Saved' : 'Watchlist')}
    </button>
  )
}
