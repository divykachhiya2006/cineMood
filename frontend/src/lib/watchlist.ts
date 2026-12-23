import { createContext, useState } from 'react'
import type { RecommendationItem } from './types'
import { isValidRecommendationItem } from './api'

type SavedItem = RecommendationItem & { savedMood: string | null }
const key = 'cinemood-watchlist-v1'

function readItems(): SavedItem[] {
  try {
    const data: unknown = JSON.parse(localStorage.getItem(key) ?? '[]')
    if (!Array.isArray(data)) return []
    return data.filter(
      (item) =>
        isValidRecommendationItem(item) &&
        item.id === item.media_type + ':' + item.source_id &&
        (item.rating === null || typeof item.rating === 'number') &&
        (item.release_year === null || typeof item.release_year === 'number') &&
        'savedMood' in item &&
        (item.savedMood === null || typeof item.savedMood === 'string'),
    )
  } catch {
    return []
  }
}

export function useWatchlistState(mood: string | null) {
  const [items, setItems] = useState(readItems)
  const [storageError, setStorageError] = useState(false)
  function toggle(movie: RecommendationItem) {
    const remaining = items.filter((item) => item.id !== movie.id)
    const next =
      remaining.length === items.length
        ? [
            {
              ...movie,
              reason: '',
              explanation: '',
              backdrop: null,
              savedMood: mood,
            },
            ...items,
          ]
        : remaining
    setItems(next)
    try {
      localStorage.setItem(key, JSON.stringify(next))
      setStorageError(false)
    } catch {
      setStorageError(true)
    }
  }
  return { items, toggle, storageError }
}

export const WatchlistContext = createContext<ReturnType<
  typeof useWatchlistState
> | null>(null)
