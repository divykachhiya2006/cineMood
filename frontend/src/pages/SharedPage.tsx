import { useEffect, useState, type ComponentProps } from 'react'
import { Link } from 'react-router'
import { MovieGrid, MovieDetailsModal } from '../components/Results'
import { SharePicks } from '../components/SharePicks'
import { getContentDetail } from '../lib/api'
import type { RecommendationItem } from '../lib/types'

async function lookup(
  id: string,
  signal: AbortSignal,
): Promise<RecommendationItem> {
  const [kind, number] = id.split(':')
  const detail = await getContentDetail(
    kind === 'movie' ? 'movie' : 'series',
    Number(number),
    signal,
  )
  if (detail.id !== id) throw new Error('Title mismatch')
  return {
    ...detail,
    language: detail.original_language,
    reason: '',
    explanation: '',
  }
}

export function SharedPage({
  ids,
  feedback,
  onFeedback,
}: { ids: string } & Pick<
  ComponentProps<typeof MovieGrid>,
  'feedback' | 'onFeedback'
>) {
  const [selected, select] = useState<RecommendationItem | null>(null)
  const [movies, setMovies] = useState<RecommendationItem[] | null>(null)
  const [attempt, retry] = useState(0)
  const keys = ids.split(',')
  const valid =
    keys.length <= 8 &&
    new Set(keys).size === keys.length &&
    keys.every((key) => /^(movie|series):[1-9][0-9]{0,11}$/.test(key))
  useEffect(() => {
    if (!valid) return
    const controller = new AbortController()
    Promise.allSettled(
      ids.split(',').map((id) => lookup(id, controller.signal)),
    ).then((items) => {
      if (!controller.signal.aborted)
        setMovies(
          items.flatMap((item) =>
            item.status === 'fulfilled' ? [item.value] : [],
          ),
        )
    })
    return () => controller.abort()
  }, [ids, valid, attempt])
  return (
    <div className="results">
      <section>
        <div className="picks-heading">
          <h1>Shared with you</h1>
          {movies && movies.length === keys.length && (
            <SharePicks movies={movies} />
          )}
        </div>
        {!valid ? (
          <p role="alert">This link is invalid. Ask for a new one.</p>
        ) : !movies ? (
          <p role="status">Loading shared picks…</p>
        ) : movies.length < keys.length ? (
          <div role="alert">
            Loaded {movies.length} of {keys.length} titles. Some may be
            unavailable.
            <button
              type="button"
              className="link"
              onClick={() => {
                setMovies(null)
                retry((n) => n + 1)
              }}
            >
              Try again
            </button>
          </div>
        ) : null}
      </section>
      {movies && (
        <MovieGrid
          shared
          movies={movies}
          select={select}
          feedback={feedback}
          onFeedback={onFeedback}
        />
      )}
      {selected && (
        <MovieDetailsModal movie={selected} close={() => select(null)} />
      )}
      <Link className="primary justify-self-center" to="/">
        Find my own picks
      </Link>
    </div>
  )
}
