import { memo, useEffect, useRef, useState, type CSSProperties } from 'react'
import { Pause, Play } from 'lucide-react'
import {
  background,
  initialPosterOffset,
  lighting,
  wallLayout,
} from './backgroundConfig'
import { PosterColumn } from './PosterColumn'
import { useBackgroundParallax } from './useBackgroundParallax'
import './background.css'

const storageKey = 'cinemood-background-paused'
const reducedMotion = '(prefers-reduced-motion: reduce)'

function readPaused() {
  try {
    return localStorage.getItem(storageKey) === 'true'
  } catch {
    return false
  }
}

function AmbientGlow({ mood }: { mood: string }) {
  const selected = Object.hasOwn(lighting, mood) ? mood : 'default'
  return (
    <div className="cinema-light" data-parallax="7">
      {Object.entries(lighting).map(([name, color]) => (
        <div
          key={name}
          style={{
            color,
            opacity: selected === name ? background.glowOpacity : 0,
          }}
        />
      ))}
    </div>
  )
}

export const CinematicBackground = memo(function CinematicBackground({
  mood,
}: {
  mood: string
}) {
  const root = useRef<HTMLDivElement>(null)
  const [offset] = useState(initialPosterOffset)
  const [layout, setLayout] = useState(wallLayout)
  const [paused, setPaused] = useState(readPaused)
  const [hidden, setHidden] = useState(() => document.hidden)
  const [reduced, setReduced] = useState(
    () => window.matchMedia(reducedMotion).matches,
  )
  const [reveal, setReveal] = useState(!paused && !reduced)
  const moving = !paused && !hidden && !reduced && !layout.mobile
  useBackgroundParallax(root, moving, layout)

  useEffect(() => {
    const motion = window.matchMedia(reducedMotion)
    const updateMotion = () => setReduced(motion.matches)
    const updateVisibility = () => setHidden(document.hidden)
    const resize = () => setLayout(wallLayout())
    motion.addEventListener('change', updateMotion)
    document.addEventListener('visibilitychange', updateVisibility)
    window.addEventListener('resize', resize)
    return () => {
      motion.removeEventListener('change', updateMotion)
      document.removeEventListener('visibilitychange', updateVisibility)
      window.removeEventListener('resize', resize)
    }
  }, [])

  function toggleMotion() {
    setReveal(false)
    setPaused(!paused)
    try {
      localStorage.setItem(storageKey, String(!paused))
    } catch {
      // Storage can be blocked. The control still works for this visit.
    }
  }

  const style = {
    '--poster-width': `${layout.posterWidth}px`,
    '--poster-gap': `${background.gap}px`,
    '--tilt': `${background.angle}deg`,
    '--entrance': `${background.entranceMs}ms`,
    '--crossfade': `${background.crossfadeMs}ms`,
  } as CSSProperties
  const label = paused ? 'Resume background motion' : 'Pause background motion'

  return (
    <>
      <div
        ref={root}
        className="edges"
        aria-hidden="true"
        style={style}
        data-moving={moving}
        data-reveal={reveal}
        data-hidden={hidden}
        data-paused={paused}
      >
        <div className="cinema-posters">
          {(['left', 'right'] as const).map((side) => (
            <div className={`cinema-side cinema-${side}`} key={side}>
              <PosterColumn
                offset={offset}
                side={side}
                depth="outer"
                layout={layout}
              />
              {layout.double && (
                <PosterColumn
                  offset={offset}
                  side={side}
                  depth="inner"
                  layout={layout}
                />
              )}
            </div>
          ))}
        </div>
        <AmbientGlow mood={mood} />
      </div>
      {!layout.mobile && !reduced && (
        <button
          type="button"
          className="cinema-motion"
          aria-label={label}
          title={label}
          onClick={toggleMotion}
        >
          {paused ? (
            <Play size={15} aria-hidden="true" />
          ) : (
            <Pause size={15} aria-hidden="true" />
          )}
        </button>
      )}
    </>
  )
})
