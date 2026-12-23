import { createContext } from 'react'
import type { RecommendationItem } from './types'
export const DiscoveryContext = createContext<{
  similar: (movie: RecommendationItem) => void
  replace?: (movie: RecommendationItem) => void
  pending: string | null
  message: { id: string; text: string } | null
} | null>(null)
