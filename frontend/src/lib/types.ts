export type MediaType = 'movie' | 'series'
export type MediaTypeOption = 'both' | 'movie' | 'series'
export type WatchingWithOption = 'alone' | 'friends' | 'family' | 'partner'

export interface ImageAsset {
  path: string
  url: string
  sizes: Record<string, string>
}

export interface OptionItem {
  value: string
  label: string
  count?: number | null
}

export interface RuntimeOption {
  value: number | null
  label: string
}

export interface PreferencesOptionsResponse {
  moods: OptionItem[]
  media_types: OptionItem[]
  watching_with: OptionItem[]
  languages: OptionItem[]
  runtime_options: RuntimeOption[]
  genres: OptionItem[]
  total_titles: number
}

export interface HealthResponse {
  status: 'ok'
  service: 'cinemood-api'
  version: string
}

export interface ReadinessResponse {
  status: 'ready' | 'degraded' | 'unavailable'
  ready: boolean
  service: 'cinemood-api'
  version: string
  recommendation_mode: 'semantic' | 'tfidf' | null
  catalog_available: boolean
  model_available: boolean
  embeddings_available: boolean
  catalog_counts: Record<string, number>
  total_titles: number
  warnings: string[]
  detail: string | null
}

export interface RecommendationRequestPayload {
  query: string
  mood: string | null
  watching_with: WatchingWithOption | null
  media_type: MediaTypeOption | null
  language: string | null
  max_runtime: number | null
  excluded_genres: string[]
  exclude_ids: string[]
  limit: number
  surprise: boolean
  seed?: number
}

export interface ParsedPreferences {
  mood: string | null
  desired_emotions: string[]
  situation: string[]
  watching_with: string | null
  media_type: MediaTypeOption | null
  language: string | null
  language_name: string | null
  max_runtime: number | null
  preferred_genres: string[]
  excluded_genres: string[]
  excluded_themes: string[]
  reference_titles: string[]
  semantic_query: string
  surprise: boolean
  intent_mode: 'rules' | 'embedding'
  uncertainty: string[]
}

export interface RecommendationItem {
  id: string
  media_type: MediaType
  source_id: number
  source_url?: string | null
  title: string
  overview: string
  genres: string[]
  release_date: string | null
  release_year: number | null
  rating: number | null
  vote_count: number | null
  runtime: number | null
  movie_runtime: number | null
  episode_runtime: number | null
  original_language: string
  language: string
  language_name: string
  poster_path: string | null
  backdrop_path: string | null
  poster: ImageAsset | null
  backdrop: ImageAsset | null
  reason: string
  explanation: string
}

export interface RecommendationResponse {
  mode: 'semantic' | 'tfidf'
  heading: string
  parsed_preferences: ParsedPreferences
  eligible: number
  filtered: Record<string, number>
  warnings: string[]
  results: RecommendationItem[]
}

export interface ContentDetailResponse {
  id: string
  media_type: MediaType
  source_id: number
  source_url?: string | null
  title: string
  overview: string
  genres: string[]
  keywords: string[]
  release_date: string | null
  release_year: number | null
  status: string
  rating: number | null
  vote_count: number | null
  weighted_rating: number | null
  runtime: number | null
  movie_runtime: number | null
  episode_runtime: number | null
  original_language: string
  language_name: string
  poster_path: string | null
  backdrop_path: string | null
  poster: ImageAsset | null
  backdrop: ImageAsset | null
  family_suitability: string
  emotions: Record<string, number>
  situations: Record<string, number>
}

export interface Preferences {
  format: MediaTypeOption
  company: WatchingWithOption | ''
  language: string
  maxRuntime: string
  excluded: string[]
}

export const defaultPreferences: Preferences = {
  format: 'both',
  company: '',
  language: '',
  maxRuntime: '',
  excluded: [],
}

export const fallbackOptions: PreferencesOptionsResponse = {
  moods: [
    { value: 'happy', label: 'Happy' },
    { value: 'sad', label: 'Sad' },
    { value: 'romantic', label: 'Romantic' },
    { value: 'stressed', label: 'Stressed' },
    { value: 'bored', label: 'Bored' },
    { value: 'adventurous', label: 'Adventurous' },
    { value: 'nostalgic', label: 'Nostalgic' },
    { value: 'curious', label: 'Curious' },
  ],
  media_types: [
    { value: 'both', label: 'Both', count: null },
    { value: 'movie', label: 'Movie', count: null },
    { value: 'series', label: 'Series', count: null },
  ],
  watching_with: [
    { value: 'alone', label: 'Alone' },
    { value: 'friends', label: 'Friends' },
    { value: 'family', label: 'Family' },
    { value: 'partner', label: 'Partner' },
  ],
  languages: [
    { value: 'en', label: 'English' },
    { value: 'hi', label: 'Hindi' },
    { value: 'gu', label: 'Gujarati' },
    { value: 'ta', label: 'Tamil' },
    { value: 'te', label: 'Telugu' },
    { value: 'ml', label: 'Malayalam' },
    { value: 'kn', label: 'Kannada' },
    { value: 'ko', label: 'Korean' },
    { value: 'ja', label: 'Japanese' },
    { value: 'fr', label: 'French' },
    { value: 'es', label: 'Spanish' },
  ],
  runtime_options: [
    { value: null, label: 'Any length' },
    { value: 45, label: 'Under 45 min' },
    { value: 90, label: 'Under 90 min' },
    { value: 120, label: 'Up to 2 hours' },
    { value: 150, label: 'Up to 2.5 hours' },
  ],
  genres: [
    { value: 'action', label: 'Action' },
    { value: 'adventure', label: 'Adventure' },
    { value: 'animation', label: 'Animation' },
    { value: 'comedy', label: 'Comedy' },
    { value: 'crime', label: 'Crime' },
    { value: 'documentary', label: 'Documentary' },
    { value: 'drama', label: 'Drama' },
    { value: 'family', label: 'Family' },
    { value: 'fantasy', label: 'Fantasy' },
    { value: 'horror', label: 'Horror' },
    { value: 'mystery', label: 'Mystery' },
    { value: 'romance', label: 'Romance' },
    { value: 'science fiction', label: 'Science fiction' },
    { value: 'thriller', label: 'Thriller' },
  ],
  total_titles: 0,
}
