import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { DiscoveryActions } from './DiscoveryActions'
import { SaveButton } from './SaveButton'
import { Link } from 'react-router'
import {
  AlertTriangle,
  ArrowLeft,
  Check,
  ChevronDown,
  Clock,
  Film,
  MessageSquare,
  RefreshCw,
  RotateCcw,
  Star,
  WifiOff,
  X,
} from 'lucide-react'
import { ApiError, getContentDetail, type ApiErrorKind } from '../lib/api'
import {
  feedbackOptions,
  isFeedbackChoice,
  type Feedback,
  type FeedbackChoice,
} from '../lib/feedback'
import type {
  ContentDetailResponse,
  ImageAsset,
  RecommendationItem,
} from '../lib/types'

function buildSrcSet(asset: ImageAsset | null | undefined): string | undefined {
  if (!asset || !asset.sizes) return undefined
  const entries = Object.entries(asset.sizes)
    .map(([key, url]) => {
      const match = /^w(\d+)$/.exec(key)
      return match ? `${url} ${match[1]}w` : null
    })
    .filter((item): item is string => item !== null)
  return entries.length > 0 ? entries.join(', ') : undefined
}

function formatRuntime(
  runtime: number | null | undefined,
  mediaType: 'movie' | 'series',
): string | null {
  if (runtime == null || runtime <= 0) return null
  if (mediaType === 'series') return `~${runtime}m / ep`
  const hours = Math.floor(runtime / 60)
  const mins = runtime % 60
  if (hours === 0) return `${mins}m`
  if (mins === 0) return `${hours}h`
  return `${hours}h ${mins}m`
}

function formatGenres(genres: string[]): string {
  if (genres.length === 0) return 'Genres unavailable'
  return genres
    .map((g) =>
      g === 'science fiction'
        ? 'Science fiction'
        : g.charAt(0).toUpperCase() + g.slice(1),
    )
    .join(', ')
}

function formatMediaType(mediaType: 'movie' | 'series'): string {
  return mediaType === 'series' ? 'Series' : 'Movie'
}

function Rating({ rating }: { rating: number | null }) {
  if (rating == null) {
    return <span className="detail-no-rating">No rating</span>
  }
  return (
    <span className="inline-flex items-center gap-1">
      <Star size={14} fill="#ffbf57" color="#ffbf57" aria-hidden="true" />
      <span>
        <span className="sr-only">Rating </span>
        {rating.toFixed(1)}
      </span>
    </span>
  )
}

function Metadata({ movie: m }: { movie: RecommendationItem }) {
  const runtimeLabel = formatRuntime(m.runtime, m.media_type)
  return (
    <div className="metadata">
      <p className="detail-format">
        {formatMediaType(m.media_type)}
        {m.release_year != null && <> · {m.release_year}</>}
      </p>
      <div className="detail-facts">
        <Rating rating={m.rating} />
        {runtimeLabel && (
          <span className="inline-flex items-center gap-1">
            <Clock size={14} aria-hidden="true" />
            <span>
              <span className="sr-only">Runtime </span>
              {runtimeLabel}
            </span>
          </span>
        )}
      </div>
    </div>
  )
}

function PosterImage({
  asset,
  title,
  year,
  sizes,
  decorative = false,
  loading = 'eager',
}: {
  asset: ImageAsset | null
  title: string
  year: number | null
  sizes: string
  decorative?: boolean
  loading?: 'eager' | 'lazy'
}) {
  const [brokenUrl, setBrokenUrl] = useState<string | null>(null)
  const url = asset?.sizes.w500 ?? asset?.sizes.w342 ?? asset?.url ?? null
  const isBroken = !url || brokenUrl === url

  if (isBroken) {
    return (
      <div
        className="poster-fallback"
        role={decorative ? undefined : 'img'}
        aria-hidden={decorative ? true : undefined}
        aria-label={decorative ? undefined : `${title} poster unavailable`}
      >
        <Film size={28} aria-hidden="true" />
        {!decorative && (
          <>
            <span className="poster-fallback-title">{title}</span>
            {year != null && (
              <span className="poster-fallback-year">{year}</span>
            )}
          </>
        )}
      </div>
    )
  }

  return (
    <img
      key={url}
      className="catalog-poster"
      src={url}
      srcSet={buildSrcSet(asset)}
      sizes={sizes}
      loading={loading}
      decoding="async"
      onLoad={(e) => e.currentTarget.classList.add('loaded')}
      alt={decorative ? '' : `${title} poster`}
      onError={() => setBrokenUrl(url)}
    />
  )
}

function PickFeedback({
  movie,
  feedback,
  onFeedback,
}: {
  movie: RecommendationItem
  feedback: Feedback
  onFeedback: (movie: RecommendationItem, choice: FeedbackChoice | null) => void
}) {
  const disclosure = useRef<HTMLDetailsElement>(null)
  const summary = useRef<HTMLElement>(null)
  const choice = feedback[movie.id]?.choice
  const label = choice ? feedbackOptions[choice].label : 'Give feedback'

  const close = () => {
    if (disclosure.current) disclosure.current.open = false
    summary.current?.focus()
  }
  const select = (value: FeedbackChoice | null) => {
    onFeedback(movie, value)
    close()
  }

  return (
    <details
      ref={disclosure}
      name="pick-feedback"
      className="pick-feedback"
      onKeyDown={(event) => {
        if (event.key === 'Escape' && disclosure.current?.open) {
          event.preventDefault()
          close()
        }
      }}
    >
      <summary
        ref={summary}
        aria-label={`${label} for ${movie.title}`}
        data-selected={Boolean(choice)}
      >
        {choice ? (
          <Check size={15} aria-hidden="true" />
        ) : (
          <MessageSquare size={15} aria-hidden="true" />
        )}
        {label}
        <ChevronDown
          size={14}
          className="feedback-chevron"
          aria-hidden="true"
        />
      </summary>
      <div
        className="feedback-choices"
        role="group"
        aria-label={`Feedback for ${movie.title}`}
      >
        {Object.keys(feedbackOptions)
          .filter(isFeedbackChoice)
          .map((value) => (
            <button
              key={value}
              type="button"
              aria-pressed={choice === value}
              onClick={() => select(value)}
            >
              <span>{feedbackOptions[value].label}</span>
              <span className="feedback-description">
                {feedbackOptions[value].description}
              </span>
            </button>
          ))}
        {choice && (
          <button
            type="button"
            className="feedback-remove"
            onClick={() => select(null)}
          >
            Remove feedback
          </button>
        )}
      </div>
    </details>
  )
}

function MatchReasons({ reason }: { reason: string }) {
  // The API separates supporting observations with a semicolon.
  const points = reason.split('; ')
  if (points.length === 1) return <p>{reason}</p>
  return (
    <ul>
      {points.map((point, index) => (
        <li key={index}>{point}</li>
      ))}
    </ul>
  )
}

export function FeaturedRecommendation({
  movie: m,
  surprise,
  open,
  children,
}: {
  movie: RecommendationItem
  surprise: boolean
  open: () => void
  children?: React.ReactNode
}) {
  const details = [
    formatMediaType(m.media_type),
    m.release_year,
    formatRuntime(m.runtime, m.media_type),
  ].filter((value) => value != null)

  return (
    <article className="feature">
      <div className="feature-art relative">
        <SaveButton movie={m} />
        <PosterImage
          asset={m.poster}
          title={m.title}
          year={m.release_year}
          sizes="(max-width: 639px) 30vw, (max-width: 1235px) 21vw, 236px"
          decorative
        />
      </div>
      <div className="feature-copy">
        <div>
          <small>{surprise ? 'Surprise highlight' : 'Top match'}</small>
          <h2>{m.title}</h2>
          <p className="feature-meta">{details.join(' · ')}</p>
        </div>
        {m.reason && (
          <div className="match-reason">
            <h3>Why this fits</h3>
            <MatchReasons reason={m.reason} />
          </div>
        )}
        <div className="feature-actions">
          <button type="button" className="primary" onClick={open}>
            View details
          </button>
          {children}
        </div>
        <DiscoveryActions movie={m} />
      </div>
    </article>
  )
}

export function MovieCard({
  movie: m,
  open,
  saved = false,
}: {
  saved?: boolean
  movie: RecommendationItem
  open: () => void
}) {
  return (
    <button type="button" className="poster" onClick={open}>
      <span className="poster-frame">
        <PosterImage
          asset={m.poster}
          title={m.title}
          year={m.release_year}
          sizes="(max-width: 639px) calc(46vw - 8px), (max-width: 899px) calc(30.67vw - 11px), (max-width: 1235px) calc(23vw - 18px), 266px"
          decorative
          loading="lazy"
        />
      </span>
      <span className="sr-only">View details for</span>{' '}
      <strong>{m.title}</strong>{' '}
      <span className="poster-meta">
        {formatMediaType(m.media_type)}
        {m.release_year != null && <> · {m.release_year}</>}
        {saved && m.runtime && <> · {formatRuntime(m.runtime, m.media_type)}</>}
      </span>
      {saved && (
        <>
          <span className="saved-genres">
            {formatGenres(m.genres.slice(0, 2))}
          </span>
          <span className="saved-summary">{m.overview}</span>
        </>
      )}
    </button>
  )
}

// Cards in a CSS grid row share a top edge, even after a breakpoint changes.
// Observe that edge once instead of counting columns or listening to scroll.
function observePicks(grid: HTMLDivElement | null) {
  if (
    !grid ||
    typeof IntersectionObserver === 'undefined' ||
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  ) {
    return
  }

  const observer = new IntersectionObserver(
    (entries) => {
      for (const { target, isIntersecting } of entries) {
        if (!isIntersecting) continue
        target.setAttribute('data-reveal', 'visible')
        observer.unobserve(target)
      }
    },
    { rootMargin: '0px 0px -48px 0px' },
  )

  for (const card of grid.children) {
    card.setAttribute('data-reveal', 'pending')
    observer.observe(card)
  }
  return () => observer.disconnect()
}

export function MovieGrid({
  movies,
  select,
  saved = false,
  feedback,
  onFeedback,
}: {
  movies: RecommendationItem[]
  saved?: boolean
  select: (m: RecommendationItem) => void
  feedback: Feedback
  onFeedback: (movie: RecommendationItem, choice: FeedbackChoice | null) => void
}) {
  if (movies.length === 0) return null
  return (
    <section>
      {!saved && <h2>More picks for your mood</h2>}
      <div
        ref={saved ? undefined : observePicks}
        className={
          saved
            ? 'saved-grid'
            : 'grid grid-cols-2 sm:grid-cols-3 min-[56.25rem]:grid-cols-4 gap-x-4 gap-y-7 min-[56.25rem]:gap-6'
        }
      >
        {movies.map((movie) => (
          <div key={movie.id} className={saved ? undefined : 'poster-card'}>
            <div className="relative">
              <MovieCard
                saved={saved}
                movie={movie}
                open={() => select(movie)}
              />
              <SaveButton movie={movie} />
            </div>
            {!saved && <DiscoveryActions movie={movie} />}
            <PickFeedback
              movie={movie}
              feedback={feedback}
              onFeedback={onFeedback}
            />
            {saved && <DiscoveryActions movie={movie} />}
          </div>
        ))}
      </div>
    </section>
  )
}

export function MovieDetailsModal({
  movie: m,
  close,
}: {
  movie: RecommendationItem
  close: () => void
}) {
  const ref = useRef<HTMLDialogElement>(null)
  const [detail, setDetail] = useState<ContentDetailResponse | null>(null)
  const [detailLoading, setDetailLoading] = useState(true)

  useLayoutEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    const opener = document.activeElement
    if (!dialog.open) {
      dialog.showModal()
    }
    return () => {
      if (dialog.open) {
        dialog.close()
      }
      if (opener instanceof HTMLElement) opener.focus()
    }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    getContentDetail(m.media_type, m.source_id, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setDetail(data)
          setDetailLoading(false)
        }
      })
      .catch((error) => {
        if (error instanceof ApiError && error.kind === 'aborted') return
        if (!controller.signal.aborted) {
          setDetailLoading(false)
        }
      })
    return () => controller.abort()
  }, [m.media_type, m.source_id])

  const genres = detail?.genres ?? m.genres
  const overview = detail?.overview ?? m.overview
  const languageName = detail?.language_name ?? m.language_name
  const keywords = detail?.keywords.slice(0, 8) ?? []

  return (
    <dialog
      ref={ref}
      aria-labelledby="movie-title"
      onKeyDown={(e) => {
        if (e.key !== 'Tab') return
        const controls = Array.from(
          e.currentTarget.querySelectorAll<HTMLElement>(
            'button:enabled, a[href], summary',
          ),
        ).filter((control) => control.getClientRects().length > 0)
        const first = controls[0],
          last = controls[controls.length - 1]
        if (e.target === (e.shiftKey ? first : last)) {
          e.preventDefault()
          const next = e.shiftKey ? last : first
          next.focus()
        }
      }}
      onCancel={(e) => {
        e.preventDefault()
        close()
      }}
      onClick={(e) => {
        if (e.target === e.currentTarget) close()
      }}
    >
      <article>
        <div className="detail-dismiss">
          <button
            type="button"
            className="dismiss"
            aria-label="Close details"
            onClick={close}
          >
            <X />
          </button>
        </div>
        <div className="detail-layout">
          <div className="detail-art">
            <PosterImage
              asset={detail?.poster ?? m.poster}
              title={m.title}
              year={m.release_year}
              sizes="(max-width: 639px) 28vw, 237px"
              decorative
            />
          </div>
          <div className="detail-title">
            <h2 id="movie-title">{m.title}</h2>
            <Metadata movie={m} />
            <SaveButton movie={m} labeled />
          </div>
          <div className="detail-content">
            <h3>Synopsis</h3>
            <p className="detail-synopsis">
              {overview || 'No synopsis available.'}
            </p>
            {m.reason && (
              <div className="match-reason">
                <h3>Why this matches your mood</h3>
                <MatchReasons reason={m.reason} />
              </div>
            )}
            <details className="detail-catalog">
              <summary>Catalog details</summary>
              <p>{formatGenres(genres)}</p>
              <p>
                Original language · {languageName || 'Unknown'}
                {detail?.status ? ` · Status: ${detail.status}` : ''}
              </p>
              {keywords.length > 0 && <p>Keywords · {keywords.join(', ')}</p>}
              {m.vote_count != null && m.vote_count > 0 && (
                <p>Rating votes · {m.vote_count.toLocaleString()}</p>
              )}
              <p className="detail-note">
                {detailLoading
                  ? 'Loading additional catalog details...'
                  : 'Metadata sourced from local catalog. Age and family suitability are not certified.'}
              </p>
            </details>
            {m.media_type === 'series' && (
              <p className="detail-note">
                Series data adapted from{' '}
                <a
                  href={
                    detail?.source_url ??
                    m.source_url ??
                    `https://www.tvmaze.com/shows/${m.source_id}`
                  }
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  TVMaze
                </a>{' '}
                under{' '}
                <a
                  href="https://creativecommons.org/licenses/by-sa/4.0/"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  CC BY-SA 4.0
                </a>
                .
              </p>
            )}
            <button
              type="button"
              className="secondary detail-close"
              onClick={close}
            >
              Close
            </button>
          </div>
        </div>
      </article>
    </dialog>
  )
}

export function LoadingSkeleton() {
  const [slow, setSlow] = useState(false)
  useEffect(() => {
    const timer = window.setTimeout(() => setSlow(true), 8000)
    return () => window.clearTimeout(timer)
  }, [])
  return (
    <div
      role="status"
      aria-live="polite"
      className="loading-picks"
      data-testid="loading-skeleton"
    >
      {slow && (
        <p className="loading-caption">
          Still looking for matches. The first search can take up to two
          minutes.
        </p>
      )}
      <div className="feature" aria-hidden="true">
        <div className="skeleton-poster" />
        <div className="feature-copy">
          <div className="space-y-4">
            <div className="skeleton-line w-20" />
            <div className="skeleton-line h-7 w-4/5" />
            <div className="skeleton-line w-1/2" />
          </div>
          <div className="space-y-3">
            <div className="skeleton-line w-full" />
            <div className="skeleton-line w-3/4" />
          </div>
          <div className="skeleton-line h-11 w-full sm:w-32" />
        </div>
      </div>
      <div aria-hidden="true" className="space-y-5">
        <div className="skeleton-line h-5 w-56 max-w-full" />
        <div className="skeleton-grid grid grid-cols-2 sm:grid-cols-3 min-[56.25rem]:grid-cols-4 gap-4 min-[56.25rem]:gap-6">
          {Array.from({ length: 4 }).map((_, index) => (
            <div key={index} className="space-y-3">
              <div className="skeleton-poster" />
              <div className="skeleton-line w-3/4" />
              <div className="skeleton-line w-1/2" />
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

export function InitialResultsState() {
  return (
    <div className="state-card" role="status">
      <h2>No active mood search yet</h2>
      <p>
        Tell CineMood how you feel or select a mood card to get personalized
        catalog recommendations.
      </p>
      <div className="state-actions">
        <Link to="/" className="primary">
          <ArrowLeft size={17} aria-hidden="true" />
          Choose your mood
        </Link>
      </div>
    </div>
  )
}

export function EmptyState({
  canResetSeen,
  onResetSeen,
}: {
  canResetSeen: boolean
  onResetSeen: () => void
}) {
  return (
    <div
      className="state-card state-empty"
      role="status"
      data-testid="empty-results"
    >
      <img
        src="/clapperboard.webp"
        alt=""
        width={224}
        height={211}
        className="w-24 sm:w-28 opacity-85"
      />
      <h2>No matching titles found</h2>
      <p>
        {canResetSeen
          ? 'Reset seen picks to include earlier suggestions, or change your filters.'
          : 'Try removing a genre exclusion, choosing another language, or allowing more time.'}
      </p>
      <div className="state-actions">
        {canResetSeen && (
          <button type="button" className="primary" onClick={onResetSeen}>
            <RotateCcw size={17} aria-hidden="true" />
            Reset seen picks
          </button>
        )}
        <Link to="/" className="secondary">
          <ArrowLeft size={17} aria-hidden="true" />
          Change mood or filters
        </Link>
      </div>
    </div>
  )
}

export function ErrorState({
  kind,
  message,
  retry,
}: {
  kind: Extract<
    ApiErrorKind,
    'api_unavailable' | 'model_unavailable' | 'invalid_input' | 'timeout'
  >
  message: string
  retry: () => void
}) {
  const title =
    kind === 'timeout'
      ? 'Recommendation request timed out'
      : kind === 'model_unavailable'
        ? 'Local recommendation model unavailable'
        : kind === 'invalid_input'
          ? 'Invalid recommendation request'
          : 'CineMood API is currently unavailable'

  const canRetry = kind !== 'invalid_input'

  return (
    <div className="state-card state-error" role="alert">
      <div className="state-icon">
        {kind === 'api_unavailable' ? (
          <WifiOff size={24} aria-hidden="true" />
        ) : (
          <AlertTriangle size={24} aria-hidden="true" />
        )}
      </div>
      <h2>{title}</h2>
      <p>{message}</p>
      <div className="state-actions">
        {canRetry && (
          <button type="button" className="primary" onClick={retry}>
            <RefreshCw size={17} aria-hidden="true" />
            Try again
          </button>
        )}
        <Link to="/" className="secondary">
          <ArrowLeft size={17} aria-hidden="true" />
          Change mood
        </Link>
      </div>
    </div>
  )
}

export function Results({
  movies,
  surprise,
  refresh,
  refreshing,
  canResetSeen,
  onResetSeen,
  feedback,
  onFeedback,
  clearFeedback,
}: {
  movies: RecommendationItem[]
  surprise: boolean
  refresh: () => void
  refreshing: boolean
  canResetSeen: boolean
  onResetSeen: () => void
  feedback: Feedback
  onFeedback: (movie: RecommendationItem, choice: FeedbackChoice | null) => void
  clearFeedback: () => void
}) {
  const [selected, select] = useState<RecommendationItem | null>(null)
  const clear = Object.keys(feedback).length > 0 && (
    <button type="button" className="feedback-reset" onClick={clearFeedback}>
      Reset browser feedback
    </button>
  )

  if (movies.length === 0) {
    return (
      <>
        <EmptyState canResetSeen={canResetSeen} onResetSeen={onResetSeen} />
        {clear}
      </>
    )
  }

  return (
    <>
      <FeaturedRecommendation
        movie={movies[0]}
        surprise={surprise}
        open={() => select(movies[0])}
      >
        <PickFeedback
          movie={movies[0]}
          feedback={feedback}
          onFeedback={onFeedback}
        />
      </FeaturedRecommendation>
      <MovieGrid
        movies={movies.slice(1)}
        select={select}
        feedback={feedback}
        onFeedback={onFeedback}
      />
      {movies.some((movie) => movie.media_type === 'series') && (
        <p className="detail-note">
          Series metadata adapted from{' '}
          <a
            href="https://www.tvmaze.com"
            target="_blank"
            rel="noopener noreferrer"
          >
            TVMaze
          </a>{' '}
          under{' '}
          <a
            href="https://creativecommons.org/licenses/by-sa/4.0/"
            target="_blank"
            rel="noopener noreferrer"
          >
            CC BY-SA 4.0
          </a>
          .
        </p>
      )}
      <div className="flex flex-wrap justify-center gap-3">
        <button
          type="button"
          className="secondary"
          onClick={refresh}
          disabled={refreshing}
        >
          <RefreshCw
            size={17}
            className={refreshing ? 'motion-safe:animate-spin' : ''}
            aria-hidden="true"
          />
          {refreshing ? 'Loading new picks...' : 'Show different picks'}
        </button>
        {clear}
      </div>
      {selected && (
        <MovieDetailsModal
          key={selected.id}
          movie={selected}
          close={() => select(null)}
        />
      )}
    </>
  )
}
