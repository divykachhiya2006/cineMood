import { useLayoutEffect, useRef, useState } from 'react'
import { FilmRibbon } from './FilmRibbon'
import { ribbonAnimator } from './ribbon'
import './intro.css'

const reducedMotion = '(prefers-reduced-motion: reduce)'
const duration = 3000

function grainTile() {
  const tile = document.createElement('canvas')
  tile.width = tile.height = 128
  const context = tile.getContext('2d')
  if (!context) return 'none'
  const pixels = context.createImageData(128, 128)
  for (let i = 0; i < pixels.data.length; i += 4) {
    pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = 255
    pixels.data[i + 3] = Math.random() * 4
  }
  context.putImageData(pixels, 0, 0)
  return `url(${tile.toDataURL()})`
}

// The browser runs the projector, reveal and flight. Only the changing SVG
// outline needs frame callbacks. Re-measure the landing on layout changes.
function prepareStage(stage: HTMLElement, target: HTMLImageElement) {
  const lockup = stage.querySelector<HTMLElement>('.intro-lockup')!
  const source = target.currentSrc || target.src
  for (const image of stage.querySelectorAll('img')) image.src = source
  const light = stage.querySelector<HTMLElement>('.intro-light')!
  const root = document.documentElement
  if (root.scrollHeight > root.clientHeight) stage.dataset.gutter = ''

  const draw = ribbonAnimator(stage.querySelector('svg')!)
  let reach = 0
  function measure() {
    const box = stage.getBoundingClientRect()
    const nav = target.getBoundingClientRect()
    const width = lockup.offsetWidth
    reach = ((box.width / 2) * 1056) / (width * 1.28) + 35
    const x = nav.left + nav.width / 2 - box.left - box.width / 2
    const y = nav.top + nav.height / 2 - box.top - box.height / 2
    lockup.style.setProperty(
      '--landing',
      `translate3d(${x}px,${y}px,0) scale(${nav.width / width})`,
    )
  }
  measure()
  const observer =
    typeof ResizeObserver === 'function' ? new ResizeObserver(measure) : null
  observer?.observe(stage)
  observer?.observe(target)
  const header = target.closest('header')
  if (header) observer?.observe(header)
  const move = lockup.getAnimations?.()[0]

  return {
    move,
    render(time: number) {
      // Avoid allocating the wordmark mask during the projector's first paint.
      if (time >= 1100 && !light.style.maskImage) {
        light.style.maskImage = `url("${source}")`
        light.style.visibility = 'visible'
      }
      draw(time, reach)
    },
    dispose() {
      observer?.disconnect()
    },
  }
}

// Mount once alongside the router. No route, data or font dependency gates App.
export function IntroAnimation({ target }: { target: string }) {
  const stage = useRef<HTMLButtonElement>(null)
  const [active, setActive] = useState(
    () => window.matchMedia?.(reducedMotion).matches === false,
  )

  useLayoutEffect(() => {
    if (!active || !stage.current) return
    const destination = document.querySelector<HTMLImageElement>(target)
    const motion = window.matchMedia(reducedMotion)
    const finish = () => setActive(false)
    const skip = (event: KeyboardEvent) => {
      if (event.key === 'Escape' || event.key === 'Tab') finish()
    }
    const timeout = window.setTimeout(finish, duration)
    const element = stage.current
    const page = window.setTimeout(() => {
      element.dataset.page = ''
    }, 1840)
    const posters = window.setTimeout(() => {
      element.dataset.posters = ''
    }, 2070)
    let frame = 0
    let sequence: ReturnType<typeof prepareStage> | undefined
    window.addEventListener('keydown', skip)
    motion.addEventListener('change', finish)
    function play(element: HTMLButtonElement, destination: HTMLImageElement) {
      destination.dataset.introTarget = ''
      sequence = prepareStage(element, destination)
      let start: number | undefined
      const tick = (now: number) => {
        start ??= now
        const clock = sequence?.move?.currentTime
        const time = typeof clock === 'number' ? clock : now - start
        if (time >= 1100 && !destination.naturalWidth) {
          finish()
          return
        }
        if (time >= 150 && !element.style.getPropertyValue('--grain')) {
          element.style.setProperty('--grain', grainTile())
        }
        if (time >= 400) sequence?.render(Math.min(time, 1200))
        if (time < 1200) frame = requestAnimationFrame(tick)
      }
      frame = requestAnimationFrame(tick)
    }
    try {
      if (!destination || motion.matches) finish()
      else play(stage.current, destination)
    } catch {
      // An unavailable drawing API must never prevent the app from mounting.
      finish()
    }
    return () => {
      destination?.removeAttribute('data-intro-target')
      cancelAnimationFrame(frame)
      window.clearTimeout(timeout)
      window.clearTimeout(page)
      window.clearTimeout(posters)
      window.removeEventListener('keydown', skip)
      motion.removeEventListener('change', finish)
      sequence?.dispose()
      element.removeAttribute('data-page')
      element.removeAttribute('data-posters')
    }
  }, [active, target])

  return active ? (
    <button
      type="button"
      className="cinemood-intro"
      aria-label="Skip intro"
      ref={stage}
      onClick={() => setActive(false)}
    >
      <span className="intro-projector">
        {Array.from({ length: 14 }, (_, i) => (
          <span
            key={i}
            style={{
              left: `${13 + ((i * 47) % 74)}%`,
              top: `${31 + ((i * 29) % 38)}%`,
              animationDelay: `-${i * 107}ms`,
            }}
          />
        ))}
      </span>
      <span className="intro-lockup">
        <FilmRibbon />
        <img className="intro-art" alt="" width="1056" height="174" />
        <img className="intro-wordmark" alt="" width="1056" height="174" />
        <span className="intro-light">
          <span />
        </span>
        <span className="intro-tagline">Every Mood Deserves a Story</span>
      </span>
    </button>
  ) : null
}
