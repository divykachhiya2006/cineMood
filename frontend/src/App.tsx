import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router'
import { AlertTriangle, ArrowLeft } from 'lucide-react'
import { WatchlistContext, useWatchlistState } from './lib/watchlist'
import { LibraryLinks, LibraryPage } from './pages/LibraryPage'
import { DiscoveryContext } from './lib/discovery'
import { Gem } from 'lucide-react'
import './discovery.css'
import { HomePage } from './pages/HomePage'
import { refinementGoals } from './lib/moodGoals'
import {
  ErrorState,
  InitialResultsState,
  LoadingSkeleton,
  Results,
} from './components/Results'
import { ApiStatus, type ApiConnectionStatus } from './components/ApiStatus'
import {
  feedbackEventChoices,
  feedbackPreferences,
  feedbackSessionId,
  readFeedback,
  saveFeedback,
  updateFeedback,
  type FeedbackChoice,
} from './lib/feedback'
import {
  ApiError,
  getPreferencesOptions,
  getReadiness,
  postFeedback,
  postRecommendations,
} from './lib/api'
import {
  defaultPreferences,
  fallbackOptions,
  type ParsedPreferences,
  type Preferences,
  type PreferencesOptionsResponse,
  type RecommendationRequestPayload,
  type RecommendationResponse,
  type RecommendationItem,
} from './lib/types'

type ResultState =
  | { status: 'idle' }
  | {
      status: 'loading'
      requestPayload: RecommendationRequestPayload
      isRefresh: boolean
    }
  | {
      status: 'success'
      data: RecommendationResponse
      requestPayload: RecommendationRequestPayload
      excludeIds: string[]
    }
  | {
      status: 'empty'
      data: RecommendationResponse
      requestPayload: RecommendationRequestPayload
      excludeIds: string[]
    }
  | {
      status: 'error'
      kind:
        'api_unavailable' | 'model_unavailable' | 'invalid_input' | 'timeout'
      message: string
      requestPayload: RecommendationRequestPayload
      excludeIds: string[]
    }

function capitalize(value: string): string {
  return value ? value[0].toUpperCase() + value.slice(1) : value
}

function buildChipsFromPayload(
  payload: RecommendationRequestPayload,
  options: PreferencesOptionsResponse,
): string[] {
  const chips: string[] = []
  if (payload.mood) chips.push(capitalize(payload.mood))
  else if (payload.query.trim()) chips.push('Your situation')
  if (payload.surprise) chips.push('Surprise me')
  if (payload.hidden_gems) chips.push('Hidden gems · Movies')
  else if (payload.media_type === 'both') chips.push('Movies & Series')
  else if (payload.media_type) chips.push(capitalize(payload.media_type))
  if (payload.watching_with) chips.push(`With ${payload.watching_with}`)
  if (payload.language) {
    const match = options.languages.find((l) => l.value === payload.language)
    chips.push(match?.label ?? payload.language.toUpperCase())
  }
  if (payload.max_runtime != null)
    chips.push(`Up to ${payload.max_runtime} min`)
  for (const g of payload.excluded_genres) chips.push(`No ${g}`)
  return chips
}

function buildChipsFromParsed(parsed: ParsedPreferences): string[] {
  const chips: string[] = []
  if (parsed.mood) {
    chips.push(capitalize(parsed.mood))
  } else if (parsed.desired_emotions.length > 0) {
    chips.push(capitalize(parsed.desired_emotions[0]))
  } else if (parsed.surprise) {
    chips.push('Surprise mix')
  } else {
    chips.push('Your situation')
  }

  for (const emotion of parsed.desired_emotions.slice(0, 2)) {
    const label = capitalize(emotion)
    if (!chips.includes(label)) chips.push(label)
  }

  if (parsed.media_type === 'movie') chips.push('Movies')
  else if (parsed.media_type === 'series') chips.push('Series')
  else chips.push('Movies & Series')

  if (parsed.watching_with) {
    chips.push(
      parsed.watching_with === 'alone'
        ? 'Solo'
        : `With ${parsed.watching_with}`,
    )
  }
  if (parsed.language_name) chips.push(parsed.language_name)
  if (parsed.max_runtime != null) chips.push(`Up to ${parsed.max_runtime} min`)
  for (const g of parsed.excluded_genres) chips.push(`No ${g}`)
  if (parsed.surprise && !chips.includes('Surprise mix')) {
    chips.push('Surprise me')
  }
  return chips
}

export function CineMoodLogo() {
  return (
    <Link className="brand" to="/">
      <img
        className="brand-logo"
        width="1056"
        height="174"
        src="/cinemood-logo.png"
        alt="CineMood"
      />
    </Link>
  )
}

export function Navbar({
  results,
  apiStatus,
  onRetryApi,
  onLeaveResults,
}: {
  results: boolean
  apiStatus: ApiConnectionStatus | null
  onRetryApi: () => void
  onLeaveResults: () => void
}) {
  return (
    <header>
      <div className="header-left">
        <CineMoodLogo />
        {results && (
          <Link
            to="/"
            className="flex items-center gap-2"
            onClick={onLeaveResults}
          >
            <ArrowLeft size={18} aria-hidden="true" />
            Change mood
          </Link>
        )}
      </div>
      <div className="library-nav">
        <LibraryLinks />
        {apiStatus && <ApiStatus status={apiStatus} onRetry={onRetryApi} />}
      </div>
    </header>
  )
}

export default function App() {
  const [mood, setMood] = useState('')
  const [desiredEmotion, setDesiredEmotion] = useState<string | null>(null)
  const [prompt, setPrompt] = useState('')
  const [prefs, setPrefs] = useState<Preferences>(defaultPreferences)
  const [options, setOptions] =
    useState<PreferencesOptionsResponse>(fallbackOptions)
  const [apiStatus, setApiStatus] = useState<ApiConnectionStatus>('checking')
  const [apiCheckTick, setApiCheckTick] = useState(0)
  const [inputError, setInputError] = useState<string | null>(null)
  const [resultState, setResultState] = useState<ResultState>({
    status: 'idle',
  })

  const location = useLocation()
  const navigate = useNavigate()
  const resultsRoute = location.pathname === '/results'
  const library =
    location.pathname === '/watchlist' || location.pathname === '/profile'
  const resultMood =
    resultsRoute &&
    (resultState.status === 'success' || resultState.status === 'empty')
      ? resultState.data.parsed_preferences.mood
      : null
  const watchlist = useWatchlistState(resultMood)
  const mainRef = useRef<HTMLElement>(null)

  const requestSeqRef = useRef(0)
  const activeAbortRef = useRef<AbortController | null>(null)
  const inFlightRef = useRef(false)
  const surpriseSeenRef = useRef<string[]>([])

  const [pending, setPending] = useState<string | null>(null)
  const [message, setMessage] = useState<{ id: string; text: string } | null>(
    null,
  )
  const [original, setOriginal] = useState<Extract<
    ResultState,
    { status: 'success' }
  > | null>(null)
  const cancelInFlight = useCallback(() => {
    requestSeqRef.current += 1
    activeAbortRef.current?.abort()
    activeAbortRef.current = null
    inFlightRef.current = false
  }, [])

  useEffect(() => {
    mainRef.current?.focus()
    document.documentElement.scrollTop = 0
  }, [location.key])

  useEffect(() => {
    if (!resultsRoute && !library) {
      cancelInFlight()
    }
  }, [resultsRoute, library, cancelInFlight])

  useEffect(() => {
    const controller = new AbortController()

    getReadiness(controller.signal)
      .then((readiness) => {
        if (controller.signal.aborted) return
        if (!readiness.catalog_available) {
          setApiStatus('catalog_unavailable')
          return
        }
        if (!readiness.model_available || !readiness.embeddings_available) {
          setApiStatus('model_unavailable')
        } else {
          setApiStatus('ready')
        }
        return getPreferencesOptions(controller.signal).then(
          (loadedOptions) => {
            if (!controller.signal.aborted) {
              setOptions(loadedOptions)
            }
          },
        )
      })
      .catch((error) => {
        if (controller.signal.aborted) return
        if (error instanceof ApiError && error.kind === 'aborted') return
        setApiStatus('offline')
      })

    return () => controller.abort()
  }, [apiCheckTick])

  useEffect(() => () => cancelInFlight(), [cancelInFlight])

  const [feedback, setFeedback] = useState(readFeedback)
  const [feedbackSession] = useState(feedbackSessionId)
  useEffect(() => saveFeedback(feedback), [feedback])

  const handleFeedback = (
    item: RecommendationItem,
    choice: FeedbackChoice | null,
  ) => {
    const current = feedback[item.id]?.choice
    const eventChoice = choice ?? current
    if (!eventChoice || choice === current) return
    const contextMood = library
      ? watchlist.items.find((saved) => saved.id === item.id)?.savedMood
      : resultMood
    setFeedback((value) => updateFeedback(value, item, choice, contextMood))
    const requestPayload =
      !library &&
      (resultState.status === 'success' || resultState.status === 'empty')
        ? resultState.requestPayload
        : null
    void postFeedback({
      session_id: feedbackSession,
      content_id: item.id,
      title: item.title,
      media_type: item.media_type,
      choice: feedbackEventChoices[eventChoice],
      action: choice === null ? 'clear' : 'set',
      genres: item.genres,
      mood: contextMood ?? requestPayload?.mood ?? null,
      language: requestPayload?.language ?? null,
      query: requestPayload?.query ?? '',
    }).catch(() => undefined)
  }

  const buildPayload = (
    surprise: boolean,
    excludeIds: string[],
    seed?: number,
  ): RecommendationRequestPayload => ({
    query: prompt.trim(),
    mood: mood || null,
    ...(desiredEmotion ? { desired_emotions: [desiredEmotion] } : {}),
    watching_with: prefs.company || null,
    media_type: prefs.format,
    language: prefs.language || null,
    max_runtime: prefs.maxRuntime ? Number(prefs.maxRuntime) : null,
    excluded_genres: prefs.excluded,
    exclude_ids: excludeIds.slice(-500),
    limit: 8,
    surprise,
    seed: seed ?? (surprise ? Math.floor(Math.random() * 1_000_000) : 42),
  })

  const executeRecommendationRequest = useCallback(
    async (
      payload: RecommendationRequestPayload,
      excludeHistory: string[],
      isRefresh: boolean,
      swap?: {
        id: string
        previous: Extract<ResultState, { status: 'success' }>
      },
    ) => {
      if (inFlightRef.current) return
      inFlightRef.current = true
      const seq = ++requestSeqRef.current
      activeAbortRef.current?.abort()
      const controller = new AbortController()
      activeAbortRef.current = controller

      setMessage(null)
      if (swap) {
        controller.signal.addEventListener('abort', () => setPending(null), {
          once: true,
        })
        setPending(swap.id)
      } else {
        if (mainRef.current?.querySelector('.results')) {
          mainRef.current.focus({ preventScroll: true })
          document.documentElement.scrollTop = 0
        }
        setResultState({
          status: 'loading',
          requestPayload: payload,
          isRefresh,
        })
      }

      try {
        const { excluded, liked } = feedbackPreferences(feedback)
        const exclusions = [...new Set([...excluded, ...payload.exclude_ids])]
        const data = await postRecommendations(
          {
            ...payload,
            exclude_ids: exclusions.slice(0, 500),
            ...(exclusions.length > 500
              ? { displayed: exclusions.slice(500) }
              : {}),
            ...(liked.length && !payload.surprise
              ? { liked_genres: liked }
              : {}),
          },
          controller.signal,
        )
        if (seq !== requestSeqRef.current || controller.signal.aborted) {
          return
        }
        const nextExcludeIds = Array.from(
          new Set([...excludeHistory, ...data.results.map((r) => r.id)]),
        ).slice(-500)

        surpriseSeenRef.current = Array.from(
          new Set([
            ...surpriseSeenRef.current,
            ...data.results.map((r) => r.id),
          ]),
        ).slice(-500)

        if (swap) {
          const next = data.results[0]
          if (
            !next ||
            swap.previous.data.results.some((item) => item.id === next.id)
          ) {
            setMessage({
              id: swap.id,
              text: 'No other match fits these filters.',
            })
            return
          }
          setResultState({
            ...swap.previous,
            excludeIds: nextExcludeIds,
            data: {
              ...swap.previous.data,
              mode: data.mode,
              warnings: [
                ...new Set([...swap.previous.data.warnings, ...data.warnings]),
              ],
              results: swap.previous.data.results.map((item) =>
                item.id === swap.id ? next : item,
              ),
            },
          })
          setMessage({ id: next.id, text: 'Replaced with ' + next.title })
          return
        }
        setResultState({
          status: data.results.length > 0 ? 'success' : 'empty',
          data,
          requestPayload: payload,
          excludeIds: nextExcludeIds,
        })
      } catch (error) {
        if (seq !== requestSeqRef.current) return
        if (error instanceof ApiError && error.kind === 'aborted') {
          return
        }
        if (swap) {
          setMessage({
            id: swap.id,
            text: 'Couldn’t replace this pick. Try again.',
          })
          return
        }
        const apiErr =
          error instanceof ApiError
            ? error
            : new ApiError(
                'api_unavailable',
                'Could not reach the recommendation service.',
              )
        const errorKind =
          apiErr.kind === 'timeout' ||
          apiErr.kind === 'model_unavailable' ||
          apiErr.kind === 'invalid_input'
            ? apiErr.kind
            : 'api_unavailable'

        setResultState({
          status: 'error',
          kind: errorKind,
          message: apiErr.message,
          requestPayload: payload,
          excludeIds: excludeHistory,
        })
      } finally {
        if (seq === requestSeqRef.current) {
          setPending(null)
          inFlightRef.current = false
          activeAbortRef.current = null
        }
      }
    },
    [feedback],
  )

  const hasValidInputSignal = (): boolean => {
    const trimmed = prompt.trim()
    const hasAlnumText = trimmed.length > 0 && /[\p{L}\p{N}]/u.test(trimmed)
    const hasPrefs =
      prefs.format !== 'both' ||
      prefs.company !== '' ||
      prefs.language !== '' ||
      prefs.maxRuntime !== '' ||
      prefs.excluded.length > 0
    return hasAlnumText || Boolean(mood) || hasPrefs
  }

  const chooseMood = useCallback((value: string) => {
    setMood(value)
    setDesiredEmotion(null)
    setInputError(null)
  }, [])

  const handleFindPicks = () => {
    if (inFlightRef.current) return
    if (prompt.length > 2000) {
      setInputError('Description must be 2,000 characters or fewer.')
      return
    }
    if (!hasValidInputSignal()) {
      setInputError(
        'Describe your situation, choose a mood, or set a preference first.',
      )
      return
    }
    setInputError(null)
    setOriginal(null)
    const payload = buildPayload(false, [], 42)
    navigate('/results')
    void executeRecommendationRequest(payload, [], false)
  }

  const handleSurprise = () => {
    if (inFlightRef.current) return
    setInputError(null)
    const seed = Math.floor(Math.random() * 1_000_000)
    setOriginal(null)
    const payload = buildPayload(true, surpriseSeenRef.current, seed)
    navigate('/results')
    void executeRecommendationRequest(payload, surpriseSeenRef.current, false)
  }

  const replacePick = (movie: RecommendationItem) => {
    if (resultState.status !== 'success' || inFlightRef.current) return
    const currentIds = resultState.data.results.map((item) => item.id)
    const ids = [
      ...resultState.excludeIds.filter((id) => !currentIds.includes(id)),
      ...currentIds,
    ]
    void executeRecommendationRequest(
      {
        ...resultState.requestPayload,
        limit: 1,
        exclude_ids: ids.slice(-500),
        use_reviewed_picks: false,
      },
      ids,
      true,
      { id: movie.id, previous: resultState },
    )
  }

  const showSimilar = (movie: RecommendationItem) => {
    if (inFlightRef.current) return
    const current =
      resultsRoute && resultState.status === 'success' ? resultState : null
    if (!current) setOriginal(null)
    else if (!original) setOriginal(current)
    const base = current?.requestPayload ?? {
      query: '',
      mood: null,
      media_type: 'both',
      language: null,
      watching_with: null,
      max_runtime: null,
      excluded_genres: [],
      limit: 8,
      seed: 42,
    }
    const history = current?.excludeIds ?? []
    if (!resultsRoute) navigate('/results')
    void executeRecommendationRequest(
      {
        ...base,
        similar_to: movie.id,
        surprise: false,
        exclude_ids: history,
        use_reviewed_picks: false,
      },
      history,
      false,
    )
  }

  const handleShowDifferentPicks = () => {
    if (
      inFlightRef.current ||
      (resultState.status !== 'success' && resultState.status !== 'empty')
    ) {
      return
    }
    const basePayload = resultState.requestPayload
    const excludeIds = resultState.excludeIds.slice(-500)
    const nextPayload: RecommendationRequestPayload = {
      ...basePayload,
      exclude_ids: excludeIds,
      use_reviewed_picks: false,
      seed: basePayload.surprise
        ? Math.floor(Math.random() * 1_000_000)
        : basePayload.seed,
    }
    void executeRecommendationRequest(nextPayload, excludeIds, true)
  }

  const handleRefine = (emotion: string | null, shorter: boolean) => {
    if (inFlightRef.current || resultState.status !== 'success') return
    const current = resultState.requestPayload
    const nextRuntime = shorter
      ? Math.min(
          current.max_runtime ?? 120,
          current.media_type === 'series' ? 45 : 90,
        )
      : current.max_runtime
    const nextPayload: RecommendationRequestPayload = {
      ...current,
      ...(emotion ? { desired_emotions: [emotion] } : {}),
      max_runtime: nextRuntime,
      exclude_ids: [],
      surprise: false,
      seed: 42,
    }
    if (emotion) setDesiredEmotion(emotion)
    if (shorter && nextRuntime != null) {
      setPrefs((previous) => ({ ...previous, maxRuntime: String(nextRuntime) }))
    }
    void executeRecommendationRequest(nextPayload, [], false)
  }

  const handleResetSeenPicks = () => {
    if (inFlightRef.current || resultState.status !== 'empty') return
    const nextPayload: RecommendationRequestPayload = {
      ...resultState.requestPayload,
      exclude_ids: [],
    }
    if (nextPayload.surprise) {
      surpriseSeenRef.current = []
    }
    void executeRecommendationRequest(nextPayload, [], false)
  }

  const handleRetry = () => {
    if (inFlightRef.current || resultState.status !== 'error') return
    void executeRecommendationRequest(
      resultState.requestPayload,
      resultState.excludeIds,
      false,
    )
  }

  const isSubmitting = resultsRoute && resultState.status === 'loading'

  const renderResultsHeader = () => {
    if (resultState.status === 'success' || resultState.status === 'empty') {
      const { data } = resultState
      const chips = buildChipsFromParsed(
        resultState.requestPayload.hidden_gems
          ? { ...data.parsed_preferences, media_type: 'movie' }
          : data.parsed_preferences,
      )
      const isModelFallback =
        data.mode === 'tfidf' ||
        data.parsed_preferences.uncertainty.includes('model_unavailable')
      const filteredWarnings = data.warnings.filter(
        (w) =>
          !(
            isModelFallback &&
            /semantic artifacts unavailable|semantic mood model unavailable|query encoder failed/i.test(
              w,
            )
          ),
      )

      return (
        <section>
          <h1 aria-live="polite">
            {resultState.status === 'empty'
              ? 'Your search preferences'
              : data.heading}
          </h1>
          <div className="flex flex-wrap gap-2">
            {chips.map((c) => (
              <span className="chip" key={c}>
                {c}
              </span>
            ))}
          </div>
          <div className="discovery-tools">
            {(resultState.data.parsed_preferences.media_type !== 'series' ||
              resultState.requestPayload.hidden_gems) && (
              <>
                <button
                  type="button"
                  className="chip"
                  disabled={!!pending}
                  aria-pressed={!!resultState.requestPayload.hidden_gems}
                  onClick={() => {
                    const current = resultState.requestPayload
                    void executeRecommendationRequest(
                      {
                        ...current,
                        hidden_gems: !current.hidden_gems,
                        exclude_ids: [],
                      },
                      [],
                      false,
                    )
                  }}
                >
                  <Gem size={16} aria-hidden="true" />
                  Hidden gems
                </button>
                <span>Movies rated 7+ with 100–999 catalog votes</span>
              </>
            )}
          </div>
          {resultState.status === 'success' &&
            !resultState.requestPayload.surprise && (
              <fieldset className="results-refine">
                <legend>Refine these picks</legend>
                <div className="flex flex-wrap gap-2">
                  {refinementGoals.map((goal) => (
                    <button
                      key={goal.label}
                      type="button"
                      className="chip"
                      aria-pressed={
                        resultState.requestPayload.desired_emotions?.[0] ===
                        goal.emotions[0]
                      }
                      onClick={() => handleRefine(goal.emotions[0], false)}
                    >
                      {goal.label}
                    </button>
                  ))}
                  <button
                    type="button"
                    className="chip"
                    disabled={
                      resultState.requestPayload.max_runtime != null &&
                      resultState.requestPayload.max_runtime <=
                        (resultState.requestPayload.media_type === 'series'
                          ? 45
                          : 90)
                    }
                    onClick={() => handleRefine(null, true)}
                  >
                    Shorter picks
                  </button>
                </div>
              </fieldset>
            )}
          {isModelFallback && (
            <p className="fallback-banner" role="status">
              <AlertTriangle size={16} aria-hidden="true" />
              <span>
                Semantic model unavailable — showing TF-IDF keyword fallback
                matches from {data.eligible.toLocaleString()} eligible catalog
                titles.
              </span>
            </p>
          )}
          {filteredWarnings.length > 0 && (
            <ul className="warnings-list" aria-label="Recommendation notes">
              {filteredWarnings.map((warning) => (
                <li key={warning}>{warning}</li>
              ))}
            </ul>
          )}
        </section>
      )
    }

    if (resultState.status === 'loading') {
      const chips = buildChipsFromPayload(resultState.requestPayload, options)
      return (
        <section>
          <h1 aria-live="polite">Finding picks for your mood...</h1>
          <div className="flex flex-wrap gap-2">
            {chips.map((c) => (
              <span className="chip" key={c}>
                {c}
              </span>
            ))}
          </div>
        </section>
      )
    }

    if (resultState.status === 'error') {
      const chips = buildChipsFromPayload(resultState.requestPayload, options)
      return (
        <section>
          <h1>Couldn’t load your picks</h1>
          <div className="flex flex-wrap gap-2">
            {chips.map((c) => (
              <span className="chip" key={c}>
                {c}
              </span>
            ))}
          </div>
        </section>
      )
    }

    return (
      <section>
        <h1>Recommendations</h1>
      </section>
    )
  }

  return (
    <WatchlistContext.Provider value={watchlist}>
      <Navbar
        results={resultsRoute}
        apiStatus={
          resultsRoute &&
          resultState.status === 'error' &&
          resultState.kind === 'api_unavailable' &&
          apiStatus === 'ready'
            ? null
            : apiStatus
        }
        onRetryApi={() => {
          setApiStatus('checking')
          setApiCheckTick((n) => n + 1)
        }}
        onLeaveResults={() => {
          cancelInFlight()
          setResultState((prev) =>
            prev.status === 'loading' ? { status: 'idle' } : prev,
          )
        }}
      />
      <DiscoveryContext.Provider
        value={{
          similar: showSimilar,
          replace: resultsRoute ? replacePick : undefined,
          pending,
          message,
        }}
      >
        <main key={location.key} ref={mainRef} tabIndex={-1}>
          {watchlist.storageError && (
            <p className="storage-note" role="alert">
              Watchlist changes are available for this visit only. Browser
              storage is unavailable.
            </p>
          )}
          {library ? (
            <LibraryPage
              profile={location.pathname === '/profile'}
              feedback={feedback}
              onFeedback={handleFeedback}
              reset={() => setFeedback({})}
              hasResults={resultState.status !== 'idle'}
            />
          ) : resultsRoute ? (
            <div className="results" data-state={resultState.status}>
              {original && (
                <button
                  type="button"
                  className="link justify-self-start"
                  onClick={() => {
                    cancelInFlight()
                    setMessage(null)
                    setResultState(original)
                    setOriginal(null)
                  }}
                >
                  <ArrowLeft size={16} />
                  Back to original picks
                </button>
              )}
              {renderResultsHeader()}
              {resultState.status === 'idle' && <InitialResultsState />}
              {resultState.status === 'loading' && <LoadingSkeleton />}
              {resultState.status === 'error' && (
                <ErrorState
                  kind={resultState.kind}
                  message={resultState.message}
                  retry={handleRetry}
                />
              )}
              {(resultState.status === 'success' ||
                resultState.status === 'empty') && (
                <Results
                  movies={resultState.data.results}
                  surprise={resultState.data.parsed_preferences.surprise}
                  refresh={handleShowDifferentPicks}
                  refreshing={false}
                  canResetSeen={resultState.excludeIds.length > 0}
                  onResetSeen={handleResetSeenPicks}
                  feedback={feedback}
                  clearFeedback={() => setFeedback({})}
                  onFeedback={handleFeedback}
                />
              )}
            </div>
          ) : (
            <HomePage
              options={options}
              prompt={prompt}
              edit={(value) => {
                setPrompt(value)
                if (inputError) setInputError(null)
              }}
              mood={mood}
              choose={chooseMood}
              desiredEmotion={desiredEmotion}
              chooseEmotion={setDesiredEmotion}
              prefs={prefs}
              update={(nextPrefs) => {
                setPrefs(nextPrefs)
                if (inputError) setInputError(null)
              }}
              resetPrefs={() => {
                setPrefs(defaultPreferences)
                setInputError(null)
              }}
              submit={handleFindPicks}
              surprise={handleSurprise}
              submitting={isSubmitting}
              inputError={inputError}
            />
          )}
        </main>
      </DiscoveryContext.Provider>
    </WatchlistContext.Provider>
  )
}
