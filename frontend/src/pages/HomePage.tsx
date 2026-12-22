import { memo, useEffect, useState } from 'react'
import {
  AlertCircle,
  ArrowRight,
  Check,
  ChevronDown,
  RotateCcw,
  Shuffle,
  SlidersHorizontal,
  Sparkles,
} from 'lucide-react'
import type {
  MediaTypeOption,
  OptionItem,
  Preferences,
  PreferencesOptionsResponse,
  WatchingWithOption,
} from '../lib/types'

const art = [
  'https://images.justwatch.com/poster/309896363/s332/the-holdovers.jpg',
  'https://images.justwatch.com/poster/305210032/s332/past-lives.jpg',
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

type MoodProps = {
  mood: string
  choose: (m: string) => void
  moodOptions: OptionItem[]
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
  const tone = tones[index % tones.length]
  const selected = item.value === mood
  return (
    <button
      type="button"
      className="tile"
      aria-pressed={selected}
      onClick={() => choose(selected ? '' : item.value)}
      style={{
        backgroundImage: `radial-gradient(ellipse at 50% 25%, ${tone}24, transparent 76%)`,
        backgroundColor: selected
          ? `color-mix(in srgb, ${tone} 17%, var(--surface))`
          : undefined,
      }}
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
}: MoodProps) {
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
    </section>
  )
})

const examples = [
  'A feel-good movie after a long day…',
  'A Hindi comedy for family night…',
  'A space adventure like Interstellar…',
  'A comforting series about friendship…',
  'A mystery under 90 minutes…',
]

type PromptProps = {
  prompt: string
  edit: (s: string) => void
  submitting: boolean
  inputError: string | null
}

export function SituationInput({
  prompt,
  edit,
  submitting,
  inputError,
}: PromptProps) {
  const [example, setExample] = useState(0)
  const [focused, setFocused] = useState(false)

  useEffect(() => {
    if (prompt || focused || submitting || inputError) return
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)')
    let timer: number | undefined
    function syncRotation() {
      window.clearInterval(timer)
      if (motion.matches || document.hidden) return
      timer = window.setInterval(() => {
        setExample((current) => (current + 1) % examples.length)
      }, 6000)
    }
    syncRotation()
    motion.addEventListener('change', syncRotation)
    document.addEventListener('visibilitychange', syncRotation)
    return () => {
      window.clearInterval(timer)
      motion.removeEventListener('change', syncRotation)
      document.removeEventListener('visibilitychange', syncRotation)
    }
  }, [focused, prompt, submitting, inputError])

  return (
    <>
      <div className="composer">
        <Sparkles aria-hidden="true" />
        <textarea
          rows={2}
          maxLength={2000}
          aria-label="Describe your situation"
          aria-invalid={Boolean(inputError)}
          aria-describedby={inputError ? 'situation-error' : undefined}
          placeholder={examples[example]}
          onFocus={() => setFocused(true)}
          onBlur={() => setFocused(false)}
          value={prompt}
          onChange={(e) => edit(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && !submitting) {
              e.currentTarget.form?.requestSubmit()
            }
          }}
        />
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
        <button
          type="button"
          className="secondary surprise-action"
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
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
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
  return (
    <div className="edges" aria-hidden="true">
      {[0, 4].map((n) => (
        <div key={n}>
          {art.slice(n, n + 4).map((url) => (
            <img
              key={url}
              alt=""
              src={url}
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
  prefs: Preferences
  update: (p: Preferences) => void
  resetPrefs: () => void
  surprise: () => void
  submitting: boolean
  inputError: string | null
}) {
  return (
    <>
      <PosterEdges />
      <form
        className="home"
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
        noValidate
      >
        <HeroSection
          prompt={prompt}
          edit={edit}
          submitting={submitting}
          inputError={inputError}
        />
        <MoodSelector mood={mood} choose={choose} moodOptions={options.moods} />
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
