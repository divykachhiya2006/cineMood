import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  ApiError,
  getContentDetail,
  getHealth,
  getPreferencesOptions,
  getReadiness,
  postRecommendations,
} from './api'
import { parseApiBaseUrl } from './config'

afterEach(() => {
  vi.useRealTimers()
})

describe('API client', () => {
  it('accepts the real health contract and omits credentials', async () => {
    const payload = { status: 'ok', service: 'cinemood-api', version: '0.1.0' }
    const fetch = vi
      .fn()
      .mockResolvedValue(new Response(JSON.stringify(payload)))
    vi.stubGlobal('fetch', fetch)
    await expect(getHealth()).resolves.toEqual(payload)
    expect(fetch).toHaveBeenCalledWith(
      expect.stringMatching(/\/api\/v1\/health$/),
      expect.objectContaining({ credentials: 'omit' }),
    )
  })

  it('rejects non-success health responses and malformed payloads', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(null, { status: 503 })),
    )
    await expect(getHealth()).rejects.toMatchObject({
      kind: 'api_unavailable',
      status: 503,
    })

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response('{"status":"ok"}')),
    )
    await expect(getHealth()).rejects.toMatchObject({
      kind: 'invalid_response',
    })
  })

  it('parses readiness degraded and 503 unavailable states cleanly', async () => {
    const degraded = {
      status: 'degraded',
      ready: true,
      service: 'cinemood-api',
      version: '0.1.0',
      recommendation_mode: 'tfidf',
      catalog_available: true,
      model_available: false,
      embeddings_available: false,
      catalog_counts: { movie: 20000 },
      total_titles: 20000,
      warnings: ['Model missing'],
      detail: 'Fallback active',
    }
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(JSON.stringify(degraded))),
    )
    await expect(getReadiness()).resolves.toEqual(degraded)

    const unavailable = {
      ...degraded,
      status: 'unavailable',
      ready: false,
      recommendation_mode: null,
      catalog_available: false,
      catalog_counts: {},
      total_titles: 0,
      detail: 'Catalog unavailable',
    }
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValue(
          new Response(JSON.stringify(unavailable), { status: 503 }),
        ),
    )
    await expect(getReadiness()).resolves.toEqual(unavailable)
  })

  it('validates preference options, recommendations, and content details', async () => {
    const options = {
      moods: [{ value: 'happy', label: 'Happy' }],
      media_types: [{ value: 'both', label: 'Both', count: 10 }],
      watching_with: [{ value: 'alone', label: 'Alone' }],
      languages: [{ value: 'en', label: 'English', count: 10 }],
      runtime_options: [{ value: null, label: 'Any length' }],
      genres: [{ value: 'comedy', label: 'Comedy', count: 5 }],
      total_titles: 10,
    }
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(JSON.stringify(options))),
    )
    await expect(getPreferencesOptions()).resolves.toEqual(options)

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: 'Bad compound ID' }), {
          status: 422,
        }),
      ),
    )
    await expect(
      postRecommendations({
        query: 'funny',
        mood: null,
        watching_with: null,
        media_type: 'both',
        language: null,
        max_runtime: null,
        excluded_genres: [],
        exclude_ids: ['bad'],
        limit: 8,
        surprise: false,
      }),
    ).rejects.toMatchObject({ kind: 'invalid_input', status: 422 })

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: 'Not found' }), {
          status: 404,
        }),
      ),
    )
    await expect(getContentDetail('movie', 999)).rejects.toMatchObject({
      kind: 'not_found',
      status: 404,
    })
  })

  it('distinguishes timeouts from network errors and cancellations', async () => {
    vi.useFakeTimers()
    vi.stubGlobal(
      'fetch',
      vi.fn(
        (_input: RequestInfo | URL, init?: RequestInit) =>
          new Promise<Response>((_resolve, reject) => {
            init?.signal?.addEventListener('abort', () => {
              reject(new DOMException('Aborted', 'AbortError'))
            })
          }),
      ),
    )

    const promise = postRecommendations(
      {
        query: 'funny',
        mood: null,
        watching_with: null,
        media_type: 'both',
        language: null,
        max_runtime: null,
        excluded_genres: [],
        exclude_ids: [],
        limit: 8,
        surprise: false,
      },
      undefined,
      100,
    )
    vi.advanceTimersByTime(150)
    await expect(promise).rejects.toBeInstanceOf(ApiError)
    await expect(promise).rejects.toMatchObject({ kind: 'timeout' })

    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed')))
    await expect(getHealth()).rejects.toMatchObject({
      kind: 'api_unavailable',
    })
  })

  it('normalizes the API base URL and rejects credentials', () => {
    expect(parseApiBaseUrl('http://localhost:8000/api/v1/')).toBe(
      'http://localhost:8000/api/v1',
    )
    expect(() =>
      parseApiBaseUrl('https://secret:password@example.com'),
    ).toThrow()
  })
})
