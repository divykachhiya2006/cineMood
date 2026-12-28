import {
  act,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from './App'
import type {
  ContentDetailResponse,
  PreferencesOptionsResponse,
  ReadinessResponse,
  RecommendationItem,
  RecommendationRequestPayload,
  RecommendationResponse,
} from './lib/types'

function makeItem(
  idNum: number,
  title: string,
  overrides: Partial<RecommendationItem> = {},
): RecommendationItem {
  return {
    id: `movie:${idNum}`,
    media_type: 'movie',
    source_id: idNum,
    title,
    overview: `Overview for ${title}.`,
    genres: ['comedy', 'drama'],
    release_date: '2022-05-10',
    release_year: 2022,
    rating: 7.8,
    vote_count: 1200,
    runtime: 102,
    movie_runtime: 102,
    episode_runtime: null,
    original_language: 'en',
    language: 'en',
    language_name: 'English',
    poster_path: `/poster${idNum}.jpg`,
    backdrop_path: `/backdrop${idNum}.jpg`,
    poster: {
      path: `/poster${idNum}.jpg`,
      url: `https://image.tmdb.org/t/p/w500/poster${idNum}.jpg`,
      sizes: {
        w185: `https://image.tmdb.org/t/p/w185/poster${idNum}.jpg`,
        w342: `https://image.tmdb.org/t/p/w342/poster${idNum}.jpg`,
        w500: `https://image.tmdb.org/t/p/w500/poster${idNum}.jpg`,
        w780: `https://image.tmdb.org/t/p/w780/poster${idNum}.jpg`,
      },
    },
    backdrop: {
      path: `/backdrop${idNum}.jpg`,
      url: `https://image.tmdb.org/t/p/w1280/backdrop${idNum}.jpg`,
      sizes: {
        w300: `https://image.tmdb.org/t/p/w300/backdrop${idNum}.jpg`,
        w780: `https://image.tmdb.org/t/p/w780/backdrop${idNum}.jpg`,
        w1280: `https://image.tmdb.org/t/p/w1280/backdrop${idNum}.jpg`,
      },
    },
    reason: 'Catalog tags suggest funny themes.',
    explanation: 'Catalog tags suggest funny themes.',
    ...overrides,
  }
}

const defaultOptions: PreferencesOptionsResponse = {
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
    { value: 'both', label: 'Both', count: 20000 },
    { value: 'movie', label: 'Movie', count: 20000 },
    { value: 'series', label: 'Series', count: 0 },
  ],
  watching_with: [
    { value: 'alone', label: 'Alone' },
    { value: 'friends', label: 'Friends' },
    { value: 'family', label: 'Family' },
    { value: 'partner', label: 'Partner' },
  ],
  languages: [
    { value: 'en', label: 'English', count: 10184 },
    { value: 'hi', label: 'Hindi', count: 417 },
  ],
  runtime_options: [
    { value: null, label: 'Any length' },
    { value: 45, label: 'Up to 45 min' },
    { value: 90, label: 'Up to 90 min' },
    { value: 120, label: 'Up to 2 hours' },
    { value: 150, label: 'Up to 2.5 hours' },
  ],
  genres: [
    { value: 'comedy', label: 'Comedy', count: 5000 },
    { value: 'drama', label: 'Drama', count: 8000 },
    { value: 'horror', label: 'Horror', count: 1800 },
  ],
  total_titles: 20000,
}

const readyHealthy: ReadinessResponse = {
  status: 'ready',
  ready: true,
  service: 'cinemood-api',
  version: '0.1.0',
  recommendation_mode: 'semantic',
  catalog_available: true,
  model_available: true,
  embeddings_available: true,
  catalog_counts: { movie: 20000 },
  total_titles: 20000,
  warnings: [],
  detail: null,
}

function makeRecResponse(
  items: RecommendationItem[],
  overrides: Partial<RecommendationResponse> = {},
): RecommendationResponse {
  return {
    mode: 'semantic',
    heading: 'Intriguing picks to spark your curiosity.',
    parsed_preferences: {
      mood: 'curious',
      desired_emotions: ['mind-bending'],
      situation: [],
      watching_with: null,
      media_type: 'both',
      language: null,
      language_name: null,
      max_runtime: null,
      preferred_genres: [],
      excluded_genres: [],
      excluded_themes: [],
      reference_titles: [],
      semantic_query: 'mind-bending',
      surprise: false,
      intent_mode: 'embedding',
      uncertainty: [],
    },
    eligible: 1200,
    filtered: {},
    warnings: [],
    results: items,
    ...overrides,
  }
}

function setupDefaultDialogMocks() {
  HTMLDialogElement.prototype.showModal = function () {
    this.open = true
  }
  HTMLDialogElement.prototype.close = function () {
    this.open = false
  }
}

beforeEach(() => {
  localStorage.clear()
  setupDefaultDialogMocks()
})

describe('CineMood full-stack UI integration', () => {
  it('shows only LinkedIn and GitHub on results and removes them on return', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) =>
        Response.json(
          String(input).endsWith('/ready') ? readyHealthy : defaultOptions,
        ),
      ),
    )
    render(
      <MemoryRouter initialEntries={['/results']}>
        <App />
      </MemoryRouter>,
    )
    await screen.findByText('Ready')
    const footer = screen.getByRole('contentinfo')
    const links = within(footer).getAllByRole('link')
    expect(links).toHaveLength(2)
    expect(links[0]).toHaveAccessibleName(/LinkedIn/)
    expect(links[0]).toHaveAttribute(
      'href',
      'https://www.linkedin.com/in/divy-kachhiya-10205139b/',
    )
    expect(links[1]).toHaveAccessibleName(/GitHub/)
    expect(links[1]).toHaveAttribute(
      'href',
      'https://github.com/divykachhiya2006',
    )
    for (const link of links) {
      expect(link).toHaveAttribute('target', '_blank')
      expect(link).toHaveAttribute('rel', 'noopener noreferrer')
    }
    fireEvent.click(screen.getByRole('link', { name: 'Change mood' }))
    await screen.findByRole('button', { name: 'Happy' })
    expect(screen.queryByRole('contentinfo')).toBeNull()
  })

  it('reveals only intersecting picks once and stops watching on unmount', async () => {
    const observed = new Set<Element>()
    type Notify = (
      entries: { target: Element; isIntersecting: boolean }[],
    ) => void
    let notify!: Notify
    vi.stubGlobal(
      'IntersectionObserver',
      class {
        constructor(callback: Notify) {
          notify = callback
        }
        observe(card: Element) {
          observed.add(card)
        }
        unobserve(card: Element) {
          observed.delete(card)
        }
        disconnect() {
          observed.clear()
        }
      },
    )
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.endsWith('/ready')) return Response.json(readyHealthy)
        if (url.endsWith('/preferences/options'))
          return Response.json(defaultOptions)
        return Response.json(
          makeRecResponse([
            makeItem(1, 'Top'),
            makeItem(2, 'First'),
            makeItem(3, 'Second'),
          ]),
        )
      }),
    )
    const { unmount } = render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByRole('button', { name: 'Happy' }))
    fireEvent.click(screen.getAllByRole('button', { name: /Find my picks/ })[0])
    await screen.findByText('First')
    const [first, second] = Array.from(observed)
    expect(first).toHaveAttribute('data-reveal', 'pending')
    notify([
      { target: first, isIntersecting: true },
      { target: second, isIntersecting: false },
    ])
    expect(first).toHaveAttribute('data-reveal', 'visible')
    expect(second).toHaveAttribute('data-reveal', 'pending')
    expect(Array.from(observed)).toEqual([second])
    unmount()
    expect(observed.size).toBe(0)
  })

  it('replaces just one pick and preserves the list when the next swap is empty', async () => {
    const sent: RecommendationRequestPayload[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (url.endsWith('/ready')) return Response.json(readyHealthy)
        if (url.endsWith('/preferences/options'))
          return Response.json(defaultOptions)
        sent.push(JSON.parse(String(init?.body)))
        const batches = [
          [makeItem(1, 'First'), makeItem(2, 'Second')],
          [makeItem(3, 'Third')],
          [],
        ]
        return Response.json(makeRecResponse(batches[sent.length - 1]))
      }),
    )
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByRole('button', { name: 'Happy' }))
    fireEvent.click(screen.getAllByRole('button', { name: /Find my picks/ })[0])
    fireEvent.click(
      await screen.findByRole('button', { name: 'Replace Second' }),
    )
    await screen.findByText('Third')
    expect(sent[1]).toMatchObject({
      limit: 1,
      exclude_ids: ['movie:1', 'movie:2'],
      mood: 'happy',
    })
    expect(screen.queryByText('Second')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Replace First' }))
    await screen.findByText(/No other match/)
    expect(screen.getByText('First')).toBeVisible()
    expect(screen.getByText('Third')).toBeVisible()
    expect(sent[2].exclude_ids).toEqual(
      expect.arrayContaining(['movie:1', 'movie:2', 'movie:3']),
    )
  })

  it('keeps saved titles independent from legacy feedback and browser resets', async () => {
    localStorage.setItem(
      'cinemood-feedback-v1',
      JSON.stringify({
        'movie:21': { choice: 'Loved it', genres: ['comedy'] },
        'series:21': { choice: 'Already watched', genres: ['drama'] },
      }),
    )
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.endsWith('/ready')) return Response.json(readyHealthy)
        if (url.endsWith('/preferences/options'))
          return Response.json(defaultOptions)
        return Response.json(makeRecResponse([makeItem(23, 'Saved movie')]))
      }),
    )
    const first = render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByRole('button', { name: 'Curious' }))
    fireEvent.click(screen.getAllByRole('button', { name: /Find my picks/ })[0])
    fireEvent.click(
      await screen.findByRole('button', { name: /Save to watchlist/ }),
    )
    first.unmount()
    render(
      <MemoryRouter initialEntries={['/profile']}>
        <App />
      </MemoryRouter>,
    )
    await screen.findByText('Ready')
    expect(screen.getByText('comedy')).toBeVisible()
    expect(screen.queryByText('drama')).toBeNull()
    fireEvent.click(
      screen.getByRole('button', { name: 'Reset browser feedback' }),
    )
    fireEvent.click(screen.getByRole('button', { name: 'Clear feedback' }))
    expect(screen.queryByText('comedy')).toBeNull()
    fireEvent.click(screen.getByRole('link', { name: 'Watchlist' }))
    expect(screen.getByText('Saved movie')).toBeVisible()
    fireEvent.click(
      screen.getByRole('button', { name: /Remove from watchlist/ }),
    )
    expect(screen.getByText('Save something for later')).toBeVisible()
  })
  it('sends the chosen mood goal and exclusions without a results refinement panel', async () => {
    const sent: RecommendationRequestPayload[] = []
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (url.endsWith('/ready'))
          return new Response(JSON.stringify(readyHealthy))
        if (url.endsWith('/preferences/options'))
          return new Response(JSON.stringify(defaultOptions))
        if (url.endsWith('/recommendations')) {
          sent.push(
            JSON.parse(String(init?.body)) as RecommendationRequestPayload,
          )
          return new Response(
            JSON.stringify(
              makeRecResponse([makeItem(sent.length, `Pick ${sent.length}`)]),
            ),
          )
        }
        return new Response('{}')
      }),
    )
    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )
    fireEvent.click(screen.getByRole('button', { name: 'Preferences' }))
    fireEvent.click(screen.getByRole('button', { name: /Exclude genres/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Horror' }))
    fireEvent.click(screen.getByRole('button', { name: 'Sad' }))
    fireEvent.click(screen.getByRole('button', { name: 'Amused' }))
    fireEvent.click(screen.getAllByRole('button', { name: /Find my picks/ })[0])
    await screen.findByText('Pick 1')
    expect(sent[0].mood).toBe('sad')
    expect(sent[0].desired_emotions).toEqual(['funny'])
    expect(sent[0].excluded_genres).toEqual(['horror'])
    expect(
      screen.queryByRole('group', { name: 'Refine these picks' }),
    ).toBeNull()
  })
  it('validates empty input before sending a request', async () => {
    const recSpy = vi.fn()
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.endsWith('/health')) {
          return new Response(
            JSON.stringify({
              status: 'ok',
              service: 'cinemood-api',
              version: '0.1.0',
            }),
          )
        }
        if (url.endsWith('/ready')) {
          return new Response(JSON.stringify(readyHealthy))
        }
        if (url.endsWith('/preferences/options')) {
          return new Response(JSON.stringify(defaultOptions))
        }
        recSpy(url)
        return new Response('{}', { status: 500 })
      }),
    )

    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )

    await screen.findByText('Ready')
    const brandLink = screen.getByRole('link', { name: 'CineMood' })
    expect(brandLink).toHaveAttribute('href', '/')
    expect(
      within(brandLink).getByRole('img', { name: 'CineMood' }),
    ).toHaveAttribute('src', '/cinemood-logo.png')
    fireEvent.click(screen.getAllByRole('button', { name: /Find my picks/ })[0])

    expect(await screen.findByRole('alert')).toHaveTextContent(
      /Describe your situation, choose a mood, or set a preference first/,
    )
    expect(recSpy).not.toHaveBeenCalled()
  })

  it('connects preferences, recommendations, modal details, non-repeating refresh, and back-navigation retention', async () => {
    const firstBatch = Array.from({ length: 8 }, (_, idx) =>
      makeItem(100 + idx, `First Pick ${idx + 1}`),
    )
    firstBatch[1].reason =
      'Original English audio; Matches your comedy genre preference.'
    firstBatch[2].reason = ''
    const secondBatch = Array.from({ length: 8 }, (_, idx) =>
      makeItem(200 + idx, `Second Pick ${idx + 1}`),
    )
    const sentPayloads: RecommendationRequestPayload[] = []
    const feedbackEvents: unknown[] = []
    localStorage.setItem(
      'cinemood-feedback-v1',
      JSON.stringify({ 'movie:99': { choice: 'Already watched', genres: [] } }),
    )
    let recCalls = 0

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (url.endsWith('/health')) {
          return new Response(
            JSON.stringify({
              status: 'ok',
              service: 'cinemood-api',
              version: '0.1.0',
            }),
          )
        }
        if (url.endsWith('/ready')) {
          return new Response(JSON.stringify(readyHealthy))
        }
        if (url.endsWith('/preferences/options')) {
          return new Response(JSON.stringify(defaultOptions))
        }
        if (url.endsWith('/recommendations')) {
          const body = JSON.parse(
            String(init?.body),
          ) as RecommendationRequestPayload
          sentPayloads.push(body)
          recCalls += 1
          const items = recCalls === 1 ? firstBatch : secondBatch
          return new Response(
            JSON.stringify(
              makeRecResponse(items, {
                parsed_preferences: {
                  mood: body.mood,
                  desired_emotions: ['mind-bending'],
                  situation: [],
                  watching_with: body.watching_with,
                  media_type: body.media_type,
                  language: body.language,
                  language_name: body.language === 'hi' ? 'Hindi' : null,
                  max_runtime: body.max_runtime,
                  preferred_genres: [],
                  excluded_genres: body.excluded_genres,
                  excluded_themes: [],
                  reference_titles: [],
                  semantic_query: 'mind-bending',
                  surprise: body.surprise,
                  intent_mode: 'embedding',
                  uncertainty: [],
                },
              }),
            ),
          )
        }
        if (url.endsWith('/feedback')) {
          feedbackEvents.push(JSON.parse(String(init?.body)))
          return new Response(
            JSON.stringify({ accepted: true, stored: true }),
            { status: 202 },
          )
        }
        if (url.includes('/content/movie/101')) {
          const detail: ContentDetailResponse = {
            ...firstBatch[1],
            keywords: ['puzzle', 'memory'],
            status: 'released',
            weighted_rating: 7.7,
            family_suitability: 'unknown',
            emotions: { 'mind-bending': 0.9 },
            situations: {},
          }
          return new Response(JSON.stringify(detail))
        }
        return new Response('{}', { status: 404 })
      }),
    )

    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )

    await screen.findByText('Ready')
    fireEvent.change(screen.getByLabelText('Describe your situation'), {
      target: { value: 'Something clever for tonight' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Curious' }))
    fireEvent.click(screen.getByRole('button', { name: /Preferences/ }))
    fireEvent.change(screen.getByLabelText('Language'), {
      target: { value: 'hi' },
    })
    fireEvent.change(screen.getByLabelText('Duration'), {
      target: { value: '90' },
    })
    fireEvent.click(screen.getByRole('button', { name: /Exclude genres/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Horror' }))
    fireEvent.click(screen.getAllByRole('button', { name: /Find my picks/ })[0])

    await screen.findByText('First Pick 1')
    expect(screen.getByText('Hindi')).toBeInTheDocument()
    expect(screen.getByText('No horror')).toBeInTheDocument()
    expect(screen.getByText('Up to 90 min')).toBeInTheDocument()
    expect(
      screen.getAllByRole('button', { name: /View details/ }),
    ).toHaveLength(8)

    expect(sentPayloads[0]).toMatchObject({
      query: 'Something clever for tonight',
      mood: 'curious',
      language: 'hi',
      max_runtime: 90,
      excluded_genres: ['horror'],
      exclude_ids: ['movie:99'],
      surprise: false,
      limit: 8,
    })

    expect(screen.queryByText('Why this pick')).toBeNull()
    expect(screen.queryByText('Original English audio')).toBeNull()
    const topMatch = screen.getByText('First Pick 1').closest('article')
    expect(topMatch).not.toBeNull()
    expect(
      within(topMatch!).getByRole('heading', { name: 'Why this fits' }),
    ).toBeVisible()
    expect(within(topMatch!).getByText(firstBatch[0].reason)).toBeVisible()

    // Open details modal and verify /content/{media_type}/{source_id} enrichment
    fireEvent.click(
      screen.getByRole('button', { name: /^View details for First Pick 2/ }),
    )
    const modal = within(screen.getByRole('dialog', { name: 'First Pick 2' }))
    fireEvent.click(modal.getByText('Catalog details'))
    expect(await modal.findByText(/Keywords · puzzle/)).toBeVisible()
    expect(modal.getByText(/Original language · English/)).toBeInTheDocument()
    fireEvent.click(modal.getByRole('button', { name: 'Close' }))
    expect(screen.queryByRole('dialog')).toBeNull()

    const feedbackTrigger = screen.getByLabelText(
      'Give feedback for First Pick 1',
    )
    expect(feedbackTrigger.closest('details')).not.toHaveAttribute('open')
    fireEvent.click(feedbackTrigger)
    expect(feedbackTrigger.closest('details')).toHaveAttribute('open')
    const feedback = within(
      screen.getByRole('group', { name: 'Feedback for First Pick 1' }),
    )
    expect(feedback.getAllByRole('button')).toHaveLength(3)
    fireEvent.click(feedback.getByRole('button', { name: /Already seen/ }))
    expect(feedbackTrigger).toHaveAccessibleName(
      'Already seen for First Pick 1',
    )
    expect(feedbackTrigger).toHaveFocus()
    fireEvent.click(feedbackTrigger)
    expect(
      feedback.getByRole('button', { name: /Already seen/ }),
    ).toHaveAttribute('aria-pressed', 'true')
    fireEvent.click(feedback.getByRole('button', { name: 'Remove feedback' }))
    expect(feedbackTrigger).toHaveAccessibleName(
      'Give feedback for First Pick 1',
    )
    fireEvent.click(feedbackTrigger)
    fireEvent.click(feedback.getByRole('button', { name: /Good fit/ }))
    expect(feedbackTrigger).toHaveAccessibleName('Good fit for First Pick 1')
    expect(feedbackEvents).toMatchObject([
      {
        content_id: firstBatch[0].id,
        choice: 'Already watched',
        action: 'set',
      },
      {
        content_id: firstBatch[0].id,
        choice: 'Already watched',
        action: 'clear',
      },
      { content_id: firstBatch[0].id, choice: 'Good match', action: 'set' },
    ])

    // Request different picks and verify compound exclude_ids are sent
    fireEvent.click(
      screen.getByRole('button', { name: /Show different picks/ }),
    )
    await screen.findByText('Second Pick 1')
    expect(sentPayloads[1]).toMatchObject({ liked_genres: ['comedy', 'drama'] })
    expect(sentPayloads[1].exclude_ids).toEqual([
      'movie:99',
      ...firstBatch.map((item) => item.id),
    ])
    expect(screen.queryByText('First Pick 1')).not.toBeInTheDocument()

    // Navigate back and confirm preferences and situation are preserved
    fireEvent.click(screen.getByRole('link', { name: /Change mood/ }))
    expect(screen.getByLabelText('Describe your situation')).toHaveValue(
      'Something clever for tonight',
    )
    expect(screen.getByRole('button', { name: 'Curious' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
    fireEvent.click(screen.getByRole('button', { name: /Preferences/ }))
    expect(screen.getByLabelText('Language')).toHaveValue('hi')
    expect(screen.getByLabelText('Duration')).toHaveValue('90')
    fireEvent.click(screen.getByRole('button', { name: /Exclude genres/ }))
    expect(screen.getByRole('button', { name: 'Horror' })).toHaveAttribute(
      'aria-pressed',
      'true',
    )
  })

  it('handles missing images, model fallback mode, and empty results with reset', async () => {
    const fallbackItem = makeItem(301, 'No Artwork Title', {
      poster_path: null,
      backdrop_path: null,
      poster: null,
      backdrop: null,
      rating: null,
      vote_count: null,
    })
    let callCount = 0

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.endsWith('/health')) {
          return new Response(
            JSON.stringify({
              status: 'ok',
              service: 'cinemood-api',
              version: '0.1.0',
            }),
          )
        }
        if (url.endsWith('/ready')) {
          return new Response(
            JSON.stringify({
              ...readyHealthy,
              status: 'degraded',
              recommendation_mode: 'tfidf',
              model_available: false,
              embeddings_available: false,
              warnings: ['Model unavailable'],
            }),
          )
        }
        if (url.endsWith('/preferences/options')) {
          return new Response(JSON.stringify(defaultOptions))
        }
        if (url.endsWith('/recommendations')) {
          callCount += 1
          if (callCount === 1) {
            return new Response(
              JSON.stringify(
                makeRecResponse(
                  [fallbackItem, makeItem(302, 'Broken Img Title')],
                  {
                    mode: 'tfidf',
                    heading: 'A fresh surprise mix from the catalog.',
                    warnings: ['Semantic artifacts unavailable or stale.'],
                  },
                ),
              ),
            )
          }
          if (callCount === 2) {
            return new Response(
              JSON.stringify(
                makeRecResponse([], {
                  mode: 'tfidf',
                  warnings: ['No remaining unseen titles match your filters.'],
                }),
              ),
            )
          }
          return new Response(
            JSON.stringify(makeRecResponse([fallbackItem], { mode: 'tfidf' })),
          )
        }
        return new Response('{}', { status: 404 })
      }),
    )

    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )

    await screen.findByText('Keyword search only')
    fireEvent.click(screen.getByRole('button', { name: /Surprise me/ }))

    await screen.findByText('No Artwork Title')
    expect(
      screen.getByText(
        /Semantic model unavailable — showing TF-IDF keyword fallback/,
      ),
    ).toBeInTheDocument()
    expect(screen.queryByText('No rating')).not.toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'View details' }))
    expect(
      within(screen.getByRole('dialog')).getByText('No rating'),
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Close details' }))

    // Simulate runtime image load failure on the second item's poster
    const brokenImg = document.querySelector('img[src*="poster302"]')
    expect(brokenImg).toHaveAttribute('loading', 'lazy')
    expect(brokenImg).toHaveAttribute('srcset', expect.stringContaining('185w'))
    expect(brokenImg).toHaveClass('catalog-poster')
    expect(brokenImg).not.toHaveClass('loaded')
    fireEvent.load(brokenImg!)
    expect(brokenImg).toHaveClass('loaded')
    expect(screen.queryByRole('img', { name: 'TMDB' })).not.toBeInTheDocument()
    expect(
      screen.queryByText('Poster images provided by TMDB.'),
    ).not.toBeInTheDocument()
    fireEvent.error(brokenImg!)
    expect(screen.getAllByText('Broken Img Title').length).toBeGreaterThan(0)

    // Refresh leads to empty state, then Reset seen picks restores results
    fireEvent.click(
      screen.getByRole('button', { name: /Show different picks/ }),
    )
    await screen.findByTestId('empty-results')
    fireEvent.click(screen.getByRole('button', { name: /Reset seen picks/ }))
    await screen.findByText('No Artwork Title')
  })

  it('prevents duplicate submissions, prevents stale overwrites, and supports retry after API/timeout errors', async () => {
    let resolveSlow!: (res: Response) => void
    let recAttempt = 0

    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input)
        if (url.endsWith('/health')) {
          return new Response(
            JSON.stringify({
              status: 'ok',
              service: 'cinemood-api',
              version: '0.1.0',
            }),
          )
        }
        if (url.endsWith('/ready')) {
          return new Response(JSON.stringify(readyHealthy))
        }
        if (url.endsWith('/preferences/options')) {
          return new Response(JSON.stringify(defaultOptions))
        }
        if (url.endsWith('/recommendations')) {
          recAttempt += 1
          if (recAttempt === 1) {
            return new Promise<Response>((resolve, reject) => {
              resolveSlow = resolve
              init?.signal?.addEventListener('abort', () => {
                reject(new DOMException('Aborted', 'AbortError'))
              })
            })
          }
          if (recAttempt === 2) {
            return new Response(JSON.stringify({ detail: 'Catalog down' }), {
              status: 503,
            })
          }
          return new Response(
            JSON.stringify(
              makeRecResponse([makeItem(401, 'Recovered Fresh Pick')]),
            ),
          )
        }
        return new Response('{}', { status: 404 })
      }),
    )

    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )

    await screen.findByText('Ready')
    fireEvent.click(screen.getByRole('button', { name: 'Happy' }))
    fireEvent.click(screen.getAllByRole('button', { name: /Find my picks/ })[0])

    // Loading state visible; duplicate submission prevented
    await screen.findByTestId('loading-skeleton')
    expect(recAttempt).toBe(1)

    // Go back while first request is still pending (cancels stale request)
    fireEvent.click(screen.getByRole('link', { name: /Change mood/ }))
    fireEvent.click(screen.getByRole('button', { name: 'Sad' }))
    fireEvent.click(screen.getAllByRole('button', { name: /Find my picks/ })[0])

    // Second request hits 503 API unavailable -> shows error + Try again
    await screen.findByText('CineMood API is currently unavailable')

    // Even if first slow promise tries to resolve late, it cannot overwrite error/newer request
    await act(async () => {
      resolveSlow?.(
        new Response(
          JSON.stringify(makeRecResponse([makeItem(999, 'Stale Ghost Movie')])),
        ),
      )
    })
    expect(screen.queryByText('Stale Ghost Movie')).not.toBeInTheDocument()

    // Click Try again -> succeeds with third request
    fireEvent.click(screen.getByRole('button', { name: /Try again/ }))
    await screen.findByText('Recovered Fresh Pick')
    await waitFor(() => expect(recAttempt).toBe(3))
  })

  it('shows initial state when visiting /results directly without an active query', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.endsWith('/health')) {
          return new Response(
            JSON.stringify({
              status: 'ok',
              service: 'cinemood-api',
              version: '0.1.0',
            }),
          )
        }
        if (url.endsWith('/ready')) {
          return new Response(JSON.stringify(readyHealthy))
        }
        if (url.endsWith('/preferences/options')) {
          return new Response(JSON.stringify(defaultOptions))
        }
        return new Response('{}', { status: 404 })
      }),
    )

    render(
      <MemoryRouter initialEntries={['/results']}>
        <App />
      </MemoryRouter>,
    )

    expect(
      await screen.findByText('No active mood search yet'),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('link', { name: /Choose your mood/ }),
    ).toBeInTheDocument()
  })

  it('displays server 422 invalid input and model unavailable errors with retry recovery', async () => {
    let attempt = 0
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.endsWith('/health')) {
          return new Response(
            JSON.stringify({
              status: 'ok',
              service: 'cinemood-api',
              version: '0.1.0',
            }),
          )
        }
        if (url.endsWith('/ready')) {
          return new Response(JSON.stringify(readyHealthy))
        }
        if (url.endsWith('/preferences/options')) {
          return new Response(JSON.stringify(defaultOptions))
        }
        if (url.endsWith('/recommendations')) {
          attempt += 1
          if (attempt === 1) {
            return new Response(
              JSON.stringify({ detail: 'Unsupported mood selection' }),
              { status: 422 },
            )
          }
          if (attempt === 2) {
            return new Response(
              JSON.stringify({ detail: 'Model encoder failed' }),
              { status: 503 },
            )
          }
          return new Response(
            JSON.stringify(
              makeRecResponse([makeItem(501, 'Retry Succeeded Pick')]),
            ),
          )
        }
        return new Response('{}', { status: 404 })
      }),
    )

    render(
      <MemoryRouter>
        <App />
      </MemoryRouter>,
    )

    await screen.findByText('Ready')
    fireEvent.click(screen.getByRole('button', { name: 'Happy' }))
    fireEvent.click(screen.getAllByRole('button', { name: /Find my picks/ })[0])

    expect(
      await screen.findByText('Invalid recommendation request'),
    ).toBeInTheDocument()
    expect(screen.getByText('Unsupported mood selection')).toBeInTheDocument()

    // Navigate back, submit again -> hits 503 model unavailable -> retry recovers
    fireEvent.click(screen.getAllByRole('link', { name: /Change mood/ })[0])
    fireEvent.click(screen.getAllByRole('button', { name: /Find my picks/ })[0])

    expect(
      await screen.findByText('Local recommendation model unavailable'),
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /Try again/ }))
    await screen.findByText('Retry Succeeded Pick')
  })
})
