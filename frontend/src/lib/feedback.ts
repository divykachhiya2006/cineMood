import type { RecommendationItem } from './types'

export const feedbackOptions = [
  'Good match',
  'Poor match',
  'Already watched',
  'Loved it',
] as const
export type FeedbackChoice = (typeof feedbackOptions)[number]
export type Feedback = Record<
  string,
  { choice: FeedbackChoice; genres: string[] }
>
export type FeedbackAction = 'set' | 'clear'

export interface FeedbackEvent {
  session_id: string
  content_id: string
  title: string
  media_type: 'movie' | 'series'
  choice: FeedbackChoice
  action: FeedbackAction
  genres: string[]
  mood: string | null
  language: string | null
  query: string
}

const storageKey = 'cinemood-feedback-v1'
const sessionKey = 'cinemood-feedback-session-v1'

export function feedbackSessionId(): string {
  try {
    const existing = localStorage.getItem(sessionKey)
    if (existing) return existing
    const value = crypto.randomUUID()
    localStorage.setItem(sessionKey, value)
    return value
  } catch {
    return crypto.randomUUID()
  }
}

export function readFeedback(): Feedback {
  try {
    const saved: unknown = JSON.parse(localStorage.getItem(storageKey) ?? '{}')
    if (!saved || typeof saved !== 'object') return {}
    return Object.fromEntries(
      Object.entries(saved).filter(
        ([id, item]) =>
          /^(movie|series):[1-9][0-9]*$/.test(id) &&
          item &&
          feedbackOptions.includes(item.choice) &&
          Array.isArray(item.genres) &&
          item.genres.every((genre: unknown) => typeof genre === 'string'),
      ),
    )
  } catch {
    return {}
  }
}

export function saveFeedback(feedback: Feedback) {
  try {
    localStorage.setItem(storageKey, JSON.stringify(feedback))
  } catch {
    // Feedback remains available for the current visit.
  }
}

export function updateFeedback(
  feedback: Feedback,
  item: RecommendationItem,
  choice: FeedbackChoice,
): Feedback {
  const next = { ...feedback }
  if (next[item.id]?.choice === choice) {
    delete next[item.id]
  } else {
    next[item.id] = { choice, genres: item.genres }
  }
  return next
}

export function feedbackPreferences(feedback: Feedback) {
  const excluded: string[] = []
  const weights = new Map<string, number>()
  for (const [id, { choice, genres }] of Object.entries(feedback)) {
    if (choice === 'Already watched' || choice === 'Poor match') {
      excluded.push(id)
      continue
    }
    for (const genre of new Set(genres)) {
      weights.set(
        genre,
        (weights.get(genre) ?? 0) + (choice === 'Loved it' ? 2 : 1),
      )
    }
  }
  const liked = [...weights]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3)
    .map(([genre]) => genre)
  return { excluded, liked }
}
