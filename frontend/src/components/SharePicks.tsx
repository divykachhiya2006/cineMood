import { useRef, useState } from 'react'
import { Check, Link2, Share2, X } from 'lucide-react'
import type { RecommendationItem } from '../lib/types'

export function SharePicks({
  movies,
  single = false,
}: {
  movies: RecommendationItem[]
  single?: boolean
}) {
  const [open, setOpen] = useState(false)
  const dialog = useRef<HTMLDialogElement>(null)
  const input = useRef<HTMLInputElement>(null)
  const [status, setStatus] = useState('')
  const url = new URL('/', window.location.origin)
  url.searchParams.set('picks', movies.map((m) => m.id).join(','))
  const title = single ? movies[0].title + ' on CineMood' : 'My CineMood picks'
  async function copy() {
    try {
      await navigator.clipboard.writeText(url.href)
      setStatus('Link copied')
    } catch {
      input.current?.select()
      setStatus('Select and copy the link above.')
    }
  }
  async function share() {
    try {
      await navigator.share({ title, url: url.href })
      dialog.current?.close()
    } catch (error) {
      if (!(error instanceof Error && error.name === 'AbortError'))
        setStatus('Sharing unavailable. Copy the link instead.')
    }
  }
  return (
    <>
      <button
        type="button"
        className="secondary share-trigger"
        onClick={() => {
          setOpen(true)
          setStatus('')
          dialog.current?.showModal()
        }}
      >
        <Share2 size={16} aria-hidden="true" />
        {single ? 'Share title' : 'Share picks'}
      </button>
      <dialog
        className="share-sheet"
        ref={dialog}
        aria-label={title}
        onClick={(e) => {
          if (e.target === dialog.current) dialog.current.close()
        }}
        onClose={() => setOpen(false)}
        onCancel={(e) => e.stopPropagation()}
        onKeyDown={(e) => e.stopPropagation()}
      >
        {open && (
          <section>
            <button
              className="dismiss"
              type="button"
              aria-label="Close sharing"
              onClick={() => dialog.current?.close()}
            >
              <X size={19} />
            </button>
            <div className="share-art" aria-hidden="true">
              {movies.slice(0, 3).map((m) => (
                <div key={m.id}>
                  <span>{m.title}</span>
                  {m.poster?.url && (
                    <img
                      src={m.poster.sizes?.w185 || m.poster.url}
                      alt=""
                      onError={(e) => {
                        e.currentTarget.hidden = true
                      }}
                    />
                  )}
                </div>
              ))}
            </div>
            <h2>{single ? movies[0].title : 'Share your picks'}</h2>
            <p>
              {single
                ? 'Send a link to this title.'
                : movies.length +
                  ' ' +
                  (movies.length === 1 ? 'title' : 'titles') +
                  ' in this exact order.'}{' '}
              Your prompts and feedback stay private.
            </p>
            <input
              ref={input}
              aria-label="Share link"
              readOnly
              value={url.href}
              onFocus={(e) => e.target.select()}
            />
            <div className="share-actions">
              <button type="button" className="primary" onClick={copy}>
                {status === 'Link copied' ? (
                  <Check size={17} />
                ) : (
                  <Link2 size={17} />
                )}
                Copy link
              </button>
              {typeof navigator.share === 'function' && (
                <button type="button" className="secondary" onClick={share}>
                  <Share2 size={17} />
                  Share
                </button>
              )}
            </div>
            <div role="status">{status}</div>
          </section>
        )}
      </dialog>
    </>
  )
}
