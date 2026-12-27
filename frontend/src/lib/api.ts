import { API_BASE_URL } from './config'
import type {
  ContentDetailResponse,
  HealthResponse,
  MediaType,
  PreferencesOptionsResponse,
  ReadinessResponse,
  RecommendationRequestPayload,
  RecommendationResponse,
  RecommendationItem,
} from './types'
import type { FeedbackEvent } from './feedback'

export type ApiErrorKind =
  | 'aborted'
  | 'timeout'
  | 'api_unavailable'
  | 'model_unavailable'
  | 'invalid_input'
  | 'not_found'
  | 'invalid_response'

export class ApiError extends Error {
  kind: ApiErrorKind
  status?: number

  constructor(kind: ApiErrorKind, message: string, status?: number) {
    super(message)
    this.name = 'ApiError'
    this.kind = kind
    this.status = status
  }
}

function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((item) => typeof item === 'string')
}

function extractErrorDetail(body: unknown): string | null {
  if (!isObject(body)) return null
  if (typeof body.detail === 'string' && body.detail.trim()) {
    return body.detail.trim()
  }
  if (Array.isArray(body.detail) && body.detail.length > 0) {
    const first = body.detail[0]
    if (isObject(first) && typeof first.msg === 'string') {
      return first.msg
    }
  }
  return null
}

async function fetchWithTimeout(
  url: string,
  init: RequestInit,
  signal?: AbortSignal,
  timeoutMs = 10000,
): Promise<Response> {
  const controller = new AbortController()
  let timedOut = false
  const onExternalAbort = () => controller.abort()

  if (signal?.aborted) {
    throw new ApiError('aborted', 'Request cancelled.')
  }
  signal?.addEventListener('abort', onExternalAbort, { once: true })
  const timer = window.setTimeout(() => {
    timedOut = true
    controller.abort()
  }, timeoutMs)

  try {
    return await fetch(url, {
      ...init,
      signal: controller.signal,
      credentials: 'omit',
    })
  } catch (error) {
    if (timedOut) {
      throw new ApiError(
        'timeout',
        'The request timed out while waiting for CineMood. Please try again.',
      )
    }
    if (
      signal?.aborted ||
      (error instanceof DOMException && error.name === 'AbortError')
    ) {
      throw new ApiError('aborted', 'Request cancelled.')
    }
    throw new ApiError(
      'api_unavailable',
      'Unable to connect to the CineMood API server.',
    )
  } finally {
    window.clearTimeout(timer)
    signal?.removeEventListener('abort', onExternalAbort)
  }
}

async function parseJsonSafe(response: Response): Promise<unknown> {
  try {
    return await response.json()
  } catch {
    return null
  }
}

function classifyHttpFailure(
  status: number,
  body: unknown,
  fallbackMessage: string,
): ApiError {
  const detail = extractErrorDetail(body) ?? fallbackMessage
  if (status === 400 || status === 422) {
    return new ApiError('invalid_input', detail, status)
  }
  if (status === 404) {
    return new ApiError('not_found', detail, status)
  }
  if (status === 503) {
    if (/model|encoder/i.test(detail) && !/catalog/i.test(detail)) {
      return new ApiError('model_unavailable', detail, status)
    }
    return new ApiError('api_unavailable', detail, status)
  }
  return new ApiError('api_unavailable', detail, status)
}

function isValidImageAsset(value: unknown): boolean {
  if (value === null || value === undefined) return true
  return (
    isObject(value) &&
    typeof value.path === 'string' &&
    typeof value.url === 'string' &&
    isObject(value.sizes)
  )
}

export function isValidRecommendationItem(
  value: unknown,
): value is RecommendationItem {
  return (
    isObject(value) &&
    typeof value.id === 'string' &&
    (value.media_type === 'movie' || value.media_type === 'series') &&
    typeof value.source_id === 'number' &&
    typeof value.title === 'string' &&
    typeof value.overview === 'string' &&
    isStringArray(value.genres) &&
    typeof value.original_language === 'string' &&
    typeof value.language_name === 'string' &&
    typeof value.reason === 'string' &&
    isValidImageAsset(value.poster) &&
    isValidImageAsset(value.backdrop)
  )
}

function isValidReadinessResponse(data: unknown): data is ReadinessResponse {
  return (
    isObject(data) &&
    (data.status === 'ready' ||
      data.status === 'degraded' ||
      data.status === 'unavailable') &&
    typeof data.ready === 'boolean' &&
    data.service === 'cinemood-api' &&
    typeof data.version === 'string' &&
    typeof data.catalog_available === 'boolean' &&
    typeof data.model_available === 'boolean' &&
    typeof data.embeddings_available === 'boolean' &&
    isStringArray(data.warnings)
  )
}

export async function getHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const response = await fetchWithTimeout(
    `${API_BASE_URL}/health`,
    { headers: { Accept: 'application/json' } },
    signal,
    90000,
  )
  if (!response.ok) {
    throw classifyHttpFailure(
      response.status,
      await parseJsonSafe(response),
      `API returned HTTP ${response.status}`,
    )
  }
  const data = await parseJsonSafe(response)
  if (
    !isObject(data) ||
    data.status !== 'ok' ||
    data.service !== 'cinemood-api' ||
    typeof data.version !== 'string'
  ) {
    throw new ApiError(
      'invalid_response',
      'The API returned an invalid health response.',
    )
  }
  return data as unknown as HealthResponse
}

export async function getReadiness(
  signal?: AbortSignal,
): Promise<ReadinessResponse> {
  const response = await fetchWithTimeout(
    `${API_BASE_URL}/ready`,
    { headers: { Accept: 'application/json' } },
    signal,
    90000,
  )
  const data = await parseJsonSafe(response)
  if (isValidReadinessResponse(data)) {
    return data
  }
  if (!response.ok) {
    throw classifyHttpFailure(
      response.status,
      data,
      `Readiness check returned HTTP ${response.status}`,
    )
  }
  throw new ApiError(
    'invalid_response',
    'The API returned an invalid readiness response.',
  )
}

export async function getPreferencesOptions(
  signal?: AbortSignal,
): Promise<PreferencesOptionsResponse> {
  const response = await fetchWithTimeout(
    `${API_BASE_URL}/preferences/options`,
    { headers: { Accept: 'application/json' } },
    signal,
    90000,
  )
  const data = await parseJsonSafe(response)
  if (!response.ok) {
    throw classifyHttpFailure(
      response.status,
      data,
      `Failed to load options (HTTP ${response.status})`,
    )
  }
  if (
    !isObject(data) ||
    !Array.isArray(data.moods) ||
    !Array.isArray(data.media_types) ||
    !Array.isArray(data.watching_with) ||
    !Array.isArray(data.languages) ||
    !Array.isArray(data.runtime_options) ||
    !Array.isArray(data.genres)
  ) {
    throw new ApiError(
      'invalid_response',
      'The API returned invalid preference options.',
    )
  }
  return data as unknown as PreferencesOptionsResponse
}

export async function postRecommendations(
  payload: RecommendationRequestPayload,
  signal?: AbortSignal,
  timeoutMs = 120000,
): Promise<RecommendationResponse> {
  const response = await fetchWithTimeout(
    `${API_BASE_URL}/recommendations`,
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    },
    signal,
    timeoutMs,
  )
  const data = await parseJsonSafe(response)
  if (!response.ok) {
    throw classifyHttpFailure(
      response.status,
      data,
      `Recommendation request failed (HTTP ${response.status})`,
    )
  }
  if (
    !isObject(data) ||
    (data.mode !== 'semantic' && data.mode !== 'tfidf') ||
    typeof data.heading !== 'string' ||
    !isObject(data.parsed_preferences) ||
    typeof data.eligible !== 'number' ||
    !isObject(data.filtered) ||
    !isStringArray(data.warnings) ||
    !Array.isArray(data.results) ||
    !data.results.every(isValidRecommendationItem)
  ) {
    throw new ApiError(
      'invalid_response',
      'The API returned an invalid recommendations response.',
    )
  }
  // Keep older API responses from showing withdrawn titles during rollouts.
  const withdrawn = new Set(['movie:646302', 'movie:1222724', 'movie:1752936'])
  data.results = data.results.filter((item) => !withdrawn.has(item.id))
  return data as unknown as RecommendationResponse
}

export async function getContentDetail(
  mediaType: MediaType,
  sourceId: number,
  signal?: AbortSignal,
): Promise<ContentDetailResponse> {
  const response = await fetchWithTimeout(
    `${API_BASE_URL}/content/${mediaType}/${sourceId}`,
    { headers: { Accept: 'application/json' } },
    signal,
    5000,
  )
  const data = await parseJsonSafe(response)
  if (!response.ok) {
    throw classifyHttpFailure(
      response.status,
      data,
      `Content lookup failed (HTTP ${response.status})`,
    )
  }
  if (
    !isObject(data) ||
    typeof data.id !== 'string' ||
    typeof data.title !== 'string' ||
    !isStringArray(data.genres) ||
    !isStringArray(data.keywords)
  ) {
    throw new ApiError(
      'invalid_response',
      'The API returned an invalid content detail response.',
    )
  }
  return data as unknown as ContentDetailResponse
}

export async function postFeedback(event: FeedbackEvent): Promise<void> {
  const response = await fetchWithTimeout(
    `${API_BASE_URL}/feedback`,
    {
      method: 'POST',
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(event),
    },
    undefined,
    8000,
  )
  if (!response.ok) {
    throw new ApiError(
      'api_unavailable',
      'Feedback was not stored.',
      response.status,
    )
  }
}
