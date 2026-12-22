import { useEffect, useRef, useState } from 'react'
import { ArrowUpRight, LoaderCircle, Sparkles } from 'lucide-react'
import './mood-composer.css'

const examples = [
  'A feel-good movie after a long day...',
  'Something that makes me believe in love again...',
  'A thriller that keeps me guessing...',
  'A comforting series about friendship...',
  'Something funny to watch with my family...',
  'A movie that feels like a warm hug...',
  'Something adventurous for tonight...',
]

export type PromptProps = {
  prompt: string
  edit: (value: string) => void
  submitting: boolean
  inputError: string | null
}

function Example({ paused }: { paused: boolean }) {
  const [index, setIndex] = useState(0)
  useEffect(() => {
    if (paused) return
    const motion = window.matchMedia('(prefers-reduced-motion: reduce)')
    let timer: number | undefined
    function sync() {
      window.clearInterval(timer)
      if (motion.matches || document.hidden) return
      timer = window.setInterval(() => {
        setIndex((current) => (current + 1) % examples.length)
      }, 4000)
    }
    sync()
    motion.addEventListener('change', sync)
    document.addEventListener('visibilitychange', sync)
    return () => {
      window.clearInterval(timer)
      motion.removeEventListener('change', sync)
      document.removeEventListener('visibilitychange', sync)
    }
  }, [paused])
  return (
    <span
      key={index}
      className="mood-example"
      aria-hidden="true"
      data-paused={paused}
    >
      {examples[index]}
    </span>
  )
}

export function MoodComposer({
  prompt,
  edit,
  submitting,
  inputError,
  helpId,
}: PromptProps & { helpId?: string }) {
  const input = useRef<HTMLTextAreaElement>(null)
  const [focused, setFocused] = useState(false)
  useEffect(() => {
    if (inputError) input.current?.focus()
  }, [inputError])

  return (
    <div className="mood-composer" data-filled={Boolean(prompt.trim())}>
      <span className="mood-trace" aria-hidden="true">
        <span />
      </span>
      <label className="mood-entry" htmlFor="situation">
        <Sparkles className="mood-spark" size={24} aria-hidden="true" />
        <span className="mood-writing">
          {/* Match wrapping without measuring the textarea on every keypress. */}
          <span aria-hidden="true" className="mood-measure">
            {prompt + '\u200b'}
          </span>
          <textarea
            ref={input}
            id="situation"
            rows={1}
            maxLength={2000}
            enterKeyHint="send"
            aria-label="Describe your situation"
            aria-invalid={Boolean(inputError)}
            aria-describedby={
              [helpId, inputError && 'situation-error']
                .filter(Boolean)
                .join(' ') || undefined
            }
            onFocus={() => setFocused(true)}
            onBlur={() => setFocused(false)}
            value={prompt}
            onChange={(event) => edit(event.target.value)}
            onKeyDown={(event) => {
              if (
                event.key !== 'Enter' ||
                event.shiftKey ||
                event.nativeEvent.isComposing ||
                event.keyCode === 229
              )
                return
              event.preventDefault()
              if (!submitting && !event.repeat)
                event.currentTarget.form?.requestSubmit()
            }}
          />
          {!prompt && (
            <Example paused={focused || submitting || Boolean(inputError)} />
          )}
        </span>
      </label>
      <button
        className="mood-send"
        type="submit"
        disabled={submitting}
        aria-busy={submitting}
        aria-label={
          submitting ? 'Finding recommendations' : 'Get recommendations'
        }
      >
        {submitting ? (
          <LoaderCircle size={21} aria-hidden="true" />
        ) : (
          <ArrowUpRight size={23} strokeWidth={2.25} aria-hidden="true" />
        )}
      </button>
    </div>
  )
}
