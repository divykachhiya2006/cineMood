import type { RecommendationItem } from './types'

export const feedbackOptions = {
  good_fit: {
    label: 'Good fit',
    description: 'Favor these genres in mood picks',
  },
  not_for_me: {
    label: 'Not for me',
    description: 'Skip this title in future picks',
  },
  already_seen: {
    label: 'Already seen',
    description: 'Leave this title out of future picks',
  },
} as const
export type FeedbackChoice = keyof typeof feedbackOptions
export type Feedback = Record<
  string,
  { choice: FeedbackChoice; genres: string[]; mood?: string; language?: string }
>
export type FeedbackAction = 'set' | 'clear'

// Keep the existing event contract compatible with deployed APIs.
export const feedbackEventChoices = {
  good_fit: 'Good match',
  not_for_me: 'Poor match',
  already_seen: 'Already watched',
} as const satisfies Record<FeedbackChoice, string>

const legacyChoices = new Map<unknown, FeedbackChoice>([
  ['Good match', 'good_fit'],
  ['Loved it', 'good_fit'],
  ['Poor match', 'not_for_me'],
  ['Already watched', 'already_seen'],
])

export interface FeedbackEvent {
  session_id: string
  content_id: string
  title: string
  media_type: 'movie' | 'series'
  choice: (typeof feedbackEventChoices)[FeedbackChoice]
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
    const feedback: Feedback = {}
    for (const [id, item] of Object.entries(saved)) {
      if (
        !/^(movie|series):[1-9][0-9]*$/.test(id) ||
        !item ||
        !Array.isArray(item.genres) ||
        !item.genres.every((genre: unknown) => typeof genre === 'string')
      )
        continue

      const choice: unknown = item.choice
      if (isFeedbackChoice(choice)) {
        feedback[id] = {
          choice,
          genres: item.genres,
          mood: typeof item.mood === 'string' ? item.mood : undefined,
          language:
            typeof item.language === 'string' ? item.language : undefined,
        }
        continue
      }
      const legacyChoice = legacyChoices.get(choice)
      if (legacyChoice)
        feedback[id] = { choice: legacyChoice, genres: item.genres }
    }
    return feedback
  } catch {
    return {}
  }
}

export function isFeedbackChoice(value: unknown): value is FeedbackChoice {
  return typeof value === 'string' && Object.hasOwn(feedbackOptions, value)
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
  choice: FeedbackChoice | null,
  mood?: string | null,
): Feedback {
  const next = { ...feedback }
  if (choice === null) {
    delete next[item.id]
  } else {
    delete next[item.id]
    next[item.id] = {
      choice,
      genres: item.genres,
      mood: mood ?? undefined,
      language: item.language_name,
    }
  }
  return next
}

export function summarizeFeedback(feedback: Feedback) {
  const excluded: string[] = []
  const weights = new Map<string, number>()
  for (const [id, { choice, genres }] of Object.entries(feedback)) {
    if (choice !== 'good_fit') {
      excluded.push(id)
      continue
    }
    for (const genre of new Set(genres)) {
      weights.set(genre, (weights.get(genre) ?? 0) + 1)
    }
  }
  return { excluded, genres: [...weights].sort((a, b) => b[1] - a[1]) }
}
export function feedbackPreferences(feedback: Feedback) {
  const { genres, excluded } = summarizeFeedback(feedback)
  const liked = genres.slice(0, 3).map(([genre]) => genre)
  return { excluded, liked }
}
