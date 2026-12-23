import { useContext, useState } from 'react'
import { Link, NavLink } from 'react-router'
import {
  ArrowLeft,
  Bookmark,
  ChartNoAxesColumn,
  Heart,
  Film,
  Languages,
  Drama,
  Popcorn,
  SlidersHorizontal,
} from 'lucide-react'
import { MovieDetailsModal, MovieGrid } from '../components/Results'
import {
  summarizeFeedback,
  type Feedback,
  type FeedbackChoice,
} from '../lib/feedback'
import { WatchlistContext } from '../lib/watchlist'
import type { RecommendationItem } from '../lib/types'
import './library.css'

export function LibraryLinks() {
  const count = useContext(WatchlistContext)?.items.length
  return (
    <nav aria-label="Personal library">
      <NavLink to="/watchlist" aria-label="Watchlist" title="Watchlist">
        <Bookmark size={18} />
        <span>Watchlist</span>
        {!!count && <b>{count}</b>}
      </NavLink>
      <NavLink to="/profile" aria-label="Taste profile" title="Taste profile">
        <ChartNoAxesColumn size={19} />
        <span>Taste profile</span>
      </NavLink>
    </nav>
  )
}

function topValues(values: (string | undefined)[]) {
  const counts = new Map<string, number>()
  for (const value of values)
    if (value && value.toLowerCase() !== 'unknown')
      counts.set(value, (counts.get(value) ?? 0) + 1)
  return [...counts].sort((a, b) => b[1] - a[1]).slice(0, 3)
}

function Breakdown({
  title,
  icon: Icon,
  rows,
  total,
}: {
  icon: typeof Film
  title: string
  rows: [string, number][]
  total: number
}) {
  if (!rows.length) return null
  return (
    <section className="breakdown">
      <h2>
        <Icon size={19} aria-hidden="true" />
        {title}
      </h2>
      {rows.map(([label, count]) => (
        <div key={label}>
          <span>{label}</span>
          <strong>{count}</strong>
          <div className="taste-track" aria-hidden="true">
            <div style={{ width: (100 * count) / total + '%' }} />
          </div>
        </div>
      ))}
    </section>
  )
}

function TasteProfile({
  feedback,
  reset,
}: {
  feedback: Feedback
  reset: () => void
}) {
  const [confirming, confirm] = useState(false)
  const entries = Object.entries(feedback)
  const good = entries.filter(([, entry]) => entry.choice === 'good_fit')
  const seen = entries.filter(
    ([, entry]) => entry.choice === 'already_seen',
  ).length
  const movies = good.filter(([id]) => id.startsWith('movie:')).length
  const { genres } = summarizeFeedback(feedback)
  const total = entries.length
  const goodEnd = (100 * good.length) / (total || 1)
  const seenEnd = (100 * (good.length + seen)) / (total || 1)
  return (
    <>
      {total > 0 && (
        <div className="taste-summary">
          <section className="feedback-overview">
            <div
              className="taste-ring"
              style={{
                background:
                  'conic-gradient(var(--accent) ' +
                  goodEnd +
                  '%, #68d8ba ' +
                  goodEnd +
                  '% ' +
                  seenEnd +
                  '%, #b69bf9 ' +
                  seenEnd +
                  '%)',
              }}
            >
              <div>
                <strong>{total}</strong>
                {total === 1 ? 'title' : 'titles'}
              </div>
            </div>
            <div className="reaction-list">
              <h2>Your feedback</h2>
              <div>
                Good fit<strong>{good.length}</strong>
              </div>
              <div>
                Already seen<strong>{seen}</strong>
              </div>
              <div>
                Not for me<strong>{total - good.length - seen}</strong>
              </div>
            </div>
          </section>
          {good.length > 0 && genres.length > 0 && (
            <Breakdown
              icon={Popcorn}
              title="Top genres"
              total={good.length}
              rows={genres.slice(0, 3)}
            />
          )}
        </div>
      )}
      {good.length ? (
        <>
          <div className="taste-intro">
            <h2>What you like</h2>
            <p>
              Based on your Good fit choices. Your top genres guide future mood
              picks.
            </p>
          </div>
          <div className="taste-grid">
            <Breakdown
              icon={Film}
              title="Formats"
              total={good.length}
              rows={[
                [movies === 1 ? 'Movie' : 'Movies', movies],
                ['Series', good.length - movies],
              ]}
            />
            <Breakdown
              icon={Drama}
              title="Moods"
              total={good.length}
              rows={topValues(good.map(([, entry]) => entry.mood))}
            />
            <Breakdown
              icon={Languages}
              title="Original languages"
              total={good.length}
              rows={topValues(good.map(([, entry]) => entry.language))}
            />
          </div>
        </>
      ) : (
        <div className="library-empty">
          <Heart />
          <h2>What feels like a good fit?</h2>
          <p>
            Choose Good fit under a recommendation to start your taste profile.
          </p>
          <Link to="/" className="primary">
            Find picks
          </Link>
        </div>
      )}
      {entries.length > 0 &&
        (confirming ? (
          <div className="flex gap-3 items-center flex-wrap">
            <p>
              Clear your feedback and title exclusions in this browser? Saved
              titles stay in your watchlist.
            </p>
            <button className="secondary" onClick={() => confirm(false)}>
              Cancel
            </button>
            <button
              className="primary"
              onClick={() => {
                reset()
                confirm(false)
              }}
            >
              Clear feedback
            </button>
          </div>
        ) : (
          <button
            className="feedback-reset justify-self-start"
            onClick={() => confirm(true)}
          >
            Reset browser feedback
          </button>
        ))}
    </>
  )
}

type Props = {
  profile: boolean
  hasResults: boolean
  feedback: Feedback
  reset: () => void
  onFeedback: (movie: RecommendationItem, choice: FeedbackChoice | null) => void
}
export function LibraryPage({
  profile,
  hasResults,
  feedback,
  onFeedback,
  reset,
}: Props) {
  const items = useContext(WatchlistContext)?.items ?? []
  const [selected, select] = useState<RecommendationItem | null>(null)
  const [format, setFormat] = useState('All')
  const [mood, setMood] = useState('')
  const moods = [
    ...new Set(
      items.map((item) => item.savedMood).filter((m): m is string => !!m),
    ),
  ]
  const filter = moods.includes(mood) ? mood : ''
  const visible = items.filter(
    (item) =>
      (!filter || item.savedMood === filter) &&
      (format === 'All' ||
        item.media_type === (format === 'Movies' ? 'movie' : 'series')),
  )
  return (
    <div className="results library">
      <Link className="library-back" to={hasResults ? '/results' : '/'}>
        <ArrowLeft size={16} />
        {hasResults ? 'Back to picks' : 'Discover'}
      </Link>
      <div className="library-title">
        <div>
          <h1>{profile ? 'Taste profile' : 'Watchlist'}</h1>
          <p>
            {profile
              ? 'Your feedback in this browser.'
              : items.length + ' saved in this browser'}
          </p>
        </div>
      </div>
      {!profile && items.length > 0 && (
        <div className="list-tools">
          <div role="group" aria-label="Format">
            {['All', 'Movies', 'Series'].map((value) => (
              <button
                type="button"
                key={value}
                aria-pressed={value === format}
                onClick={() => setFormat(value)}
              >
                {value}
              </button>
            ))}
          </div>
          {moods.length > 0 && (
            <label>
              <SlidersHorizontal size={16} aria-hidden="true" />
              <span className="sr-only">Saved mood</span>
              <select value={filter} onChange={(e) => setMood(e.target.value)}>
                <option value="">All moods</option>
                {moods.map((value) => (
                  <option key={value} value={value}>
                    {value.charAt(0).toUpperCase() + value.slice(1)}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>
      )}
      {profile ? (
        <TasteProfile feedback={feedback} reset={reset} />
      ) : (
        <>
          {visible.length ? (
            <MovieGrid
              saved
              movies={visible}
              select={select}
              feedback={feedback}
              onFeedback={onFeedback}
            />
          ) : items.length ? (
            <div className="library-empty">
              <SlidersHorizontal />
              <h2>No saved titles match these filters</h2>
              <button
                className="secondary"
                onClick={() => {
                  setFormat('All')
                  setMood('')
                }}
              >
                Clear filters
              </button>
            </div>
          ) : (
            <div className="library-empty">
              <Bookmark />
              <h2>Save something for later</h2>
              <p>Use the bookmark on a movie or series to keep it here.</p>
              <Link className="primary" to={hasResults ? '/results' : '/'}>
                {hasResults ? 'Browse picks' : 'Find picks'}
              </Link>
            </div>
          )}
          {visible.some((item) => item.media_type === 'series') && (
            <p className="detail-note">
              Series metadata adapted from{' '}
              <a href="https://www.tvmaze.com/">TVMaze</a> under{' '}
              <a href="https://creativecommons.org/licenses/by-sa/4.0/">
                CC BY-SA 4.0
              </a>
              .
            </p>
          )}
          {selected && (
            <MovieDetailsModal movie={selected} close={() => select(null)} />
          )}
        </>
      )}
    </div>
  )
}
