import type { Party } from '../lib/party'
import { ModePicker, Together } from '../components/Together'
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
  ChevronDown,
  RotateCcw,
  Shuffle,
  SlidersHorizontal,
} from 'lucide-react'
import { MoodComposer, type PromptProps } from '../components/MoodComposer'
import { moodGoals } from '../lib/moodGoals'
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
          <div className="flex flex-wrap gap-2">
            {goals.map(({ label, emotions: [emotion] }) => (
              <button
                key={label}
                type="button"
                className="chip"
                aria-pressed={desiredEmotion === emotion}
                onClick={() =>
                  chooseEmotion(desiredEmotion === emotion ? null : emotion)
                }
              >
                {label}
              </button>
            ))}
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

export function PreferencePanel({
  grouped = false,
  prefs,
  update,
  resetPrefs,
  options,
  surprise,
  submitting,
}: {
  grouped?: boolean
  prefs: Preferences
  update: (p: Preferences) => void
  resetPrefs: () => void
  options: PreferencesOptionsResponse
  surprise: () => void
  submitting: boolean
}) {
  const [open, toggle] = useState(false)
  const activeCount =
    [
      prefs.format !== 'both',
      !grouped && prefs.company !== '',
      prefs.language !== '',
      prefs.maxRuntime !== '',
    ].filter(Boolean).length + prefs.excluded.length

  return (
    <section className="prefs">
      <div
        className={grouped ? 'preference-actions single' : 'preference-actions'}
      >
        <button
          className="secondary preference-action"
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
        {!grouped && (
          <button
            type="button"
            className="secondary surprise-action"
            onClick={surprise}
            disabled={submitting}
          >
            <Shuffle size={18} aria-hidden="true" />
            Surprise me
          </button>
        )}
      </div>
      <div className="expansion" inert={!open} aria-hidden={!open}>
        <div className="clip-panel">
          <div id="options">
            <div
              className={
                grouped
                  ? 'grid sm:grid-cols-3 gap-3'
                  : 'grid grid-cols-2 md:grid-cols-4 gap-3'
              }
            >
              <label>
                Format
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
              </label>
              {!grouped && (
                <label>
                  Watching with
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
                </label>
              )}
              <label>
                Language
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
              </label>
              <label>
                Available time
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
              </label>
            </div>
            <fieldset>
              <legend>Excluded genres</legend>
              <div className="flex flex-wrap gap-2">
                {options.genres.map((genre) => {
                  const on = prefs.excluded.includes(genre.value)
                  return (
                    <button
                      className="chip"
                      type="button"
                      key={genre.value}
                      aria-pressed={on}
                      onClick={() =>
                        update({
                          ...prefs,
                          excluded: on
                            ? prefs.excluded.filter((x) => x !== genre.value)
                            : [...prefs.excluded, genre.value],
                        })
                      }
                    >
                      {genre.label}
                    </button>
                  )
                })}
              </div>
            </fieldset>
            {activeCount > 0 && (
              <div className="mt-4 flex justify-end">
                <button
                  type="button"
                  className="link text-xs"
                  onClick={resetPrefs}
                >
                  <RotateCcw size={14} aria-hidden="true" />
                  Reset preferences
                </button>
              </div>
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
  party,
  changeParty,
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
  party: Party
  changeParty: (p: Party) => void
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
  const grouped = party.mode !== 'solo'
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
        <ModePicker party={party} change={changeParty} />
        {grouped ? (
          <Together party={party} change={changeParty} />
        ) : (
          <>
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
          </>
        )}
        <PreferencePanel
          grouped={grouped}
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
          disabled={submitting || (grouped && !party.votes.every(Boolean))}
        >
          {submitting
            ? 'Finding picks...'
            : grouped
              ? 'Find our picks'
              : 'Find my picks'}
          <ArrowRight size={20} aria-hidden="true" />
        </button>
      </form>
    </>
  )
}
