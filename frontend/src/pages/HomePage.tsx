import {
  memo,
  useEffect,
  useRef,
  useState,
  useTransition,
  type CSSProperties,
} from 'react'
import {
  AlertCircle,
  ArrowRight,
  Check,
  Film,
  Globe,
  Users,
  Clock,
  Ban,
  X,
  ChevronDown,
  RotateCcw,
  Shuffle,
  SlidersHorizontal,
} from 'lucide-react'
import { MoodComposer, type PromptProps } from '../components/MoodComposer'
import { emotionDetails, moodGoals } from '../lib/moodGoals'
import type {
  MediaTypeOption,
  OptionItem,
  Preferences,
  PreferencesOptionsResponse,
  WatchingWithOption,
} from '../lib/types'

const rockstarPoster = '/rockstar-catalog-poster.png'

const art = [
  'https://images.justwatch.com/poster/309896363/s332/the-holdovers.jpg',
  rockstarPoster,
  'https://images.justwatch.com/poster/176292253/s332/midnight-in-paris.jpg',
  'https://images.justwatch.com/poster/195048302/s332/miss-sunshine.jpg',
  'https://images.justwatch.com/poster/346903971/s332/the-bear.jpg',
  'https://images.justwatch.com/poster/131734409/s332/the-grand-budapest-hotel.jpg',
  'https://images.justwatch.com/poster/244771434/s332/the-secret-life-of-walter-mitty.jpg',
  'https://images.justwatch.com/poster/262928685/s332/paddington-2.jpg',
]

const tones = [
  '#ffba28',
  '#549cff',
  '#ff6898',
  '#4bd7ac',
  '#b381fd',
  '#ff9748',
  '#ffba28',
  '#66cdff',
]

function moodTone(index: number) {
  return index < 0 ? undefined : tones[index % tones.length]
}

type MoodProps = {
  mood: string
  choose: (m: string) => void
  moodOptions: OptionItem[]
  desiredEmotion: string | null
  chooseEmotion: (value: string | null) => void
}

export function MoodCard({
  index,
  item,
  mood,
  choose,
}: {
  index: number
  item: OptionItem
  mood: string
  choose: (m: string) => void
}) {
  const tone = moodTone(index)
  const selected = item.value === mood
  return (
    <button
      type="button"
      className="tile"
      aria-pressed={selected}
      onClick={() => choose(selected ? '' : item.value)}
      style={{ '--tone': tone } as CSSProperties}
    >
      <img
        src={'/moods/' + item.label + '.svg'}
        alt=""
        onError={(e) => {
          e.currentTarget.style.display = 'none'
        }}
      />
      {item.label}
      {selected && (
        <Check className="mood-check" strokeWidth={3} aria-hidden="true" />
      )}
    </button>
  )
}

export const MoodSelector = memo(function MoodSelector({
  mood,
  choose,
  moodOptions,
  desiredEmotion,
  chooseEmotion,
}: MoodProps) {
  const goals = mood ? moodGoals[mood] : undefined
  return (
    <section>
      <h2 className="divider">Or choose your mood</h2>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 sm:gap-4">
        {moodOptions.map((item, index) => (
          <MoodCard
            key={item.value}
            index={index}
            item={item}
            mood={mood}
            choose={choose}
          />
        ))}
      </div>
      {goals && (
        <div
          className="mood-goals"
          role="group"
          aria-labelledby="mood-goals-title"
        >
          <div className="mood-goals-heading">
            <h3 id="mood-goals-title">How would you like to feel?</h3>
            <span>Optional</span>
          </div>
          <div className="mood-goal-options">
            {goals.map((emotion) => {
              const { label, icon: Icon } = emotionDetails[emotion]
              return (
                <button
                  key={emotion}
                  type="button"
                  className="chip"
                  aria-pressed={desiredEmotion === emotion}
                  onClick={() =>
                    chooseEmotion(desiredEmotion === emotion ? null : emotion)
                  }
                >
                  <Icon size={15} aria-hidden="true" />
                  {label}
                </button>
              )
            })}
          </div>
        </div>
      )}
    </section>
  )
})

export function SituationInput(props: PromptProps) {
  const { inputError } = props
  return (
    <>
      <div className="mood-ambient">
        <MoodComposer {...props} />
      </div>
      {inputError && (
        <p id="situation-error" className="input-error" role="alert">
          <AlertCircle size={16} aria-hidden="true" />
          <span>{inputError}</span>
        </p>
      )}
    </>
  )
}

export function HeroSection(props: PromptProps) {
  return (
    <section>
      <h1>
        What are you in the <span>mood</span> for?
      </h1>
      <p>Tell us how you feel. We'll find something worth watching.</p>
      <SituationInput {...props} />
    </section>
  )
}

const commonGenres = new Set([
  'action',
  'adventure',
  'animation',
  'comedy',
  'crime',
  'drama',
  'fantasy',
  'horror',
  'mystery',
  'romance',
  'science fiction',
  'thriller',
])

export function PreferencePanel({
  prefs,
  update,
  resetPrefs,
  options,
  surprise,
  submitting,
}: {
  prefs: Preferences
  update: (p: Preferences) => void
  resetPrefs: () => void
  options: PreferencesOptionsResponse
  surprise: () => void
  submitting: boolean
}) {
  const [open, toggle] = useState(false)
  const [genresOpen, setGenresOpen] = useState(false)
  const [showAll, setShowAll] = useState(false)
  const toggleRef = useRef<HTMLButtonElement>(null)
  const common = options.genres.filter((g) => commonGenres.has(g.value))
  const more = options.genres.filter((g) => !commonGenres.has(g.value))
  const selected = prefs.excluded.map(
    (value) =>
      options.genres.find((g) => g.value === value) ?? { value, label: value },
  )
  const choices =
    showAll || !common.length
      ? [...common, ...more]
      : [...common, ...selected.filter((g) => !commonGenres.has(g.value))]
  const activeCount =
    [
      prefs.format !== 'both',
      prefs.company !== '',
      prefs.language !== '',
      prefs.maxRuntime !== '',
    ].filter(Boolean).length + prefs.excluded.length

  return (
    <section className="prefs">
      <div className="preference-actions">
        <button
          className="preference-action"
          type="button"
          aria-expanded={open}
          aria-controls="options"
          onClick={() => toggle(!open)}
        >
          <SlidersHorizontal size={18} aria-hidden="true" />
          Preferences
          {activeCount > 0 && (
            <span className="preference-count">
              {activeCount}
              <span className="sr-only"> active</span>
            </span>
          )}
          <ChevronDown
            size={16}
            aria-hidden="true"
            className={open ? 'rotate-180' : ''}
          />
        </button>
        <button
          type="button"
          className="surprise-action"
          onClick={surprise}
          disabled={submitting}
        >
          <Shuffle size={18} aria-hidden="true" />
          Surprise me
        </button>
      </div>
      <div className="expansion" inert={!open} aria-hidden={!open}>
        <div className="clip-panel">
          <div id="options">
            <div className="preference-fields">
              <label>
                <span>
                  <Film size={15} aria-hidden="true" /> Format
                </span>
                <select
                  value={prefs.format}
                  onChange={(e) =>
                    update({
                      ...prefs,
                      format: e.target.value as MediaTypeOption,
                    })
                  }
                >
                  {options.media_types.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.count === 0
                        ? `${opt.label} (0 in catalog)`
                        : opt.label}
                    </option>
                  ))}
                </select>
                <ChevronDown size={15} aria-hidden="true" />
              </label>
              <label>
                <span>
                  <Users size={15} aria-hidden="true" /> Watching with
                </span>
                <select
                  value={prefs.company}
                  onChange={(e) =>
                    update({
                      ...prefs,
                      company: e.target.value as WatchingWithOption | '',
                    })
                  }
                >
                  <option value="">Anyone</option>
                  {options.watching_with.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
                <ChevronDown size={15} aria-hidden="true" />
              </label>
              <label>
                <span>
                  <Globe size={15} aria-hidden="true" /> Language
                </span>
                <select
                  value={prefs.language}
                  onChange={(e) =>
                    update({ ...prefs, language: e.target.value })
                  }
                >
                  <option value="">Any language</option>
                  {options.languages.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
                <ChevronDown size={15} aria-hidden="true" />
              </label>
              <label>
                <span>
                  <Clock size={15} aria-hidden="true" /> Duration
                </span>
                <select
                  value={prefs.maxRuntime}
                  onChange={(e) =>
                    update({ ...prefs, maxRuntime: e.target.value })
                  }
                >
                  {options.runtime_options.map((opt) => (
                    <option
                      key={opt.value ?? 'any'}
                      value={opt.value === null ? '' : String(opt.value)}
                    >
                      {opt.label}
                    </option>
                  ))}
                </select>
                <ChevronDown size={15} aria-hidden="true" />
              </label>
            </div>
            <div className="genre-heading">
              <button
                type="button"
                ref={toggleRef}
                aria-expanded={genresOpen}
                aria-controls="genre-options"
                onClick={() => setGenresOpen(!genresOpen)}
              >
                <Ban size={15} aria-hidden="true" /> Exclude genres
                {selected.length > 0 && (
                  <span>
                    {selected.length}
                    <span className="sr-only"> selected</span>
                  </span>
                )}
                <ChevronDown
                  size={16}
                  aria-hidden="true"
                  className={genresOpen ? 'rotate-180' : ''}
                />
              </button>
              {activeCount > 0 && (
                <button
                  type="button"
                  className="preferences-reset"
                  onClick={() => {
                    resetPrefs()
                    toggleRef.current?.focus()
                  }}
                >
                  <RotateCcw size={13} aria-hidden="true" /> Reset all
                </button>
              )}
            </div>
            <div id="genre-options" className="genre-list">
              {(genresOpen ? choices : selected).map(({ value, label }) => {
                const on = prefs.excluded.includes(value)
                return (
                  <button
                    type="button"
                    key={value}
                    className="chip"
                    aria-pressed={genresOpen ? on : undefined}
                    aria-label={
                      genresOpen ? undefined : 'Remove ' + label + ' exclusion'
                    }
                    onClick={() => {
                      update({
                        ...prefs,
                        excluded: on
                          ? prefs.excluded.filter((x) => x !== value)
                          : [...prefs.excluded, value],
                      })
                      if (!genresOpen) toggleRef.current?.focus()
                    }}
                  >
                    {label}
                    {on && <X size={13} aria-hidden="true" />}
                  </button>
                )
              })}
            </div>
            {genresOpen && common.length > 0 && more.length > 0 && (
              <button
                type="button"
                className="more-genres"
                aria-expanded={showAll}
                onClick={() => setShowAll(!showAll)}
              >
                {showAll ? 'Show fewer genres' : 'Show all genres'}{' '}
                <ChevronDown
                  size={14}
                  aria-hidden="true"
                  className={showAll ? 'rotate-180' : ''}
                />
              </button>
            )}
          </div>
        </div>
      </div>
    </section>
  )
}

const PosterEdges = memo(function PosterEdges() {
  const edges = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const layer = edges.current
    if (!layer) return
    const motion = window.matchMedia(
      '(min-width: 640px) and (any-pointer: fine) and (prefers-reduced-motion: no-preference)',
    )

    const move = (event: PointerEvent) => {
      if (event.pointerType !== 'mouse') return
      const x = 1 - (2 * event.clientX) / window.innerWidth
      const y = 1 - (2 * event.clientY) / window.innerHeight
      // Cap the total displacement at 5px, including at the corners.
      const scale = 5 / Math.max(1, Math.hypot(x, y))
      layer.style.setProperty(
        '--poster-offset',
        `${x * scale}px ${y * scale}px`,
      )
    }
    const reset = () => layer.style.removeProperty('--poster-offset')
    const stop = () => {
      window.removeEventListener('pointermove', move)
      window.removeEventListener('blur', reset)
      document.removeEventListener('pointerleave', reset)
      reset()
    }
    const sync = () => {
      if (!motion.matches) return stop()
      window.addEventListener('pointermove', move, { passive: true })
      window.addEventListener('blur', reset)
      document.addEventListener('pointerleave', reset)
    }
    sync()
    motion.addEventListener('change', sync)
    return () => {
      motion.removeEventListener('change', sync)
      stop()
    }
  }, [])

  return (
    <div ref={edges} className="edges" aria-hidden="true">
      {[0, 4].map((n) => (
        <div key={n}>
          {art.slice(n, n + 4).map((url) => (
            <img
              key={url}
              alt=""
              src={url}
              className={url === rockstarPoster ? 'rockstar-poster' : undefined}
              loading="lazy"
              fetchPriority="low"
              decoding="async"
              onError={(e) => {
                e.currentTarget.style.visibility = 'hidden'
              }}
            />
          ))}
        </div>
      ))}
    </div>
  )
})

export function HomePage({
  submit,
  options,
  prompt,
  edit,
  mood,
  choose,
  desiredEmotion,
  chooseEmotion,
  prefs,
  update,
  resetPrefs,
  surprise,
  submitting,
  inputError,
}: {
  submit: () => void
  options: PreferencesOptionsResponse
  prompt: string
  edit: (s: string) => void
  mood: string
  choose: (m: string) => void
  desiredEmotion: string | null
  chooseEmotion: (value: string | null) => void
  prefs: Preferences
  update: (p: Preferences) => void
  resetPrefs: () => void
  surprise: () => void
  submitting: boolean
  inputError: string | null
}) {
  const [pending, startTransition] = useTransition()
  const moodIndex = options.moods.findIndex((item) => item.value === mood)
  return (
    <>
      <PosterEdges />
      <form
        className="home"
        style={{ '--mood-glow': moodTone(moodIndex) } as CSSProperties}
        onSubmit={(e) => {
          e.preventDefault()
          startTransition(submit)
        }}
        noValidate
      >
        <HeroSection
          prompt={prompt}
          edit={edit}
          submitting={submitting || pending}
          inputError={inputError}
        />
        <MoodSelector
          mood={mood}
          choose={choose}
          moodOptions={options.moods}
          desiredEmotion={desiredEmotion}
          chooseEmotion={chooseEmotion}
        />
        <PreferencePanel
          prefs={prefs}
          update={update}
          resetPrefs={resetPrefs}
          options={options}
          surprise={surprise}
          submitting={submitting}
        />
        <button
          type="submit"
          className="primary find-picks-action"
          disabled={submitting}
        >
          {submitting ? 'Finding picks...' : 'Find my picks'}
          <ArrowRight size={20} aria-hidden="true" />
        </button>
      </form>
    </>
  )
}
