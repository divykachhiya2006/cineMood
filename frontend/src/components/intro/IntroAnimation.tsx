import { useLayoutEffect, useRef, useState } from 'react'
import { FilmRibbon } from './FilmRibbon'
import { ease, ribbonAnimator } from './ribbon'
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

function createSequence(stage: HTMLElement, target: HTMLImageElement) {
  const projector = stage.querySelector<HTMLElement>('.intro-projector')!
  const lockup = stage.querySelector<HTMLElement>('.intro-lockup')!
  const logo = stage.querySelector<HTMLImageElement>('.intro-art')!
  const wordmark = stage.querySelector<HTMLImageElement>('.intro-wordmark')!
  const light = stage.querySelector<HTMLElement>('.intro-light')!
  const tagline = stage.querySelector<HTMLElement>('.intro-tagline')!
  const film = stage.querySelector('svg')!
  const draw = ribbonAnimator(film)
  const root = document.documentElement
  if (root.scrollHeight > root.clientHeight) stage.dataset.gutter = ''
  const grain = grainTile()
  logo.src = target.currentSrc || target.src
  wordmark.src = logo.src
  light.style.maskImage = `url("${logo.src}")`

  return (time: number) => {
    const reveal = ease(time, 1200, 1780)
    // Ease out early enough to clear the heading before the page brightens.
    const fly = 1 - (1 - ease(time, 2300, 2950)) ** 2
    const fade = ease(time, 2690, 2980)
    const glow = ease(time, 0, 400) * (1 - ease(time, 540, 1010))
    const ambient = ease(time, 1320, 2000) * (1 - ease(time, 2300, 2640))
    const resolve = ease(time, 1110, 1180)

    // Measure in viewport coordinates, without transforming the destination.
    // Recheck during flight for font swaps, status changes and screen rotation.
    const width = lockup.offsetWidth
    const scale = 1 + 0.28 * (1 - reveal)
    let x = ((528 - 169) / 1056) * width * scale * (1 - reveal)
    let y = -width * 0.035 * reveal
    let size = scale
    if (time >= 2300) {
      const rect = target.getBoundingClientRect()
      x = (rect.left + rect.width / 2 - stage.clientWidth / 2) * fly
      y += (rect.top + rect.height / 2 - stage.clientHeight / 2 - y) * fly
      size += (rect.width / width - size) * fly
      root.style.setProperty('--intro-rise', `${10 * (1 - fade)}px`)
    }
    lockup.style.transform = `translate3d(${x}px,${y}px,0) scale(${size})`
    stage.style.setProperty('--curtain', String(1 - fade))
    stage.style.setProperty('--ambient', String(ambient))
    if (time >= 160 && !stage.style.getPropertyValue('--grain')) {
      stage.style.setProperty('--grain', grain)
    }
    if (time >= 2050 && !stage.hasAttribute('data-hold')) {
      stage.dataset.hold = ''
    }
    projector.style.opacity = String(glow)
    projector.style.transform = `scale(${0.24 + 0.92 * ease(time, 0, 700)})`

    if (time >= 400 && time < 1200) {
      draw(time, ((stage.clientWidth / 2) * 1056) / (width * scale) + 35)
    }
    film.style.opacity = String(1 - ease(time, 1170, 1200))
    logo.style.opacity = String(resolve)
    const crop = `inset(0 ${66 * (1 - ease(time, 1220, 1730))}% 0 34%)`
    wordmark.style.clipPath = crop
    const blur = ease(time, 1220, 1340) * (1 - ease(time, 1350, 1710))
    wordmark.style.filter = blur ? `blur(${blur * 2}px)` : 'none'
    light.style.clipPath = crop
    light.style.backgroundPosition = `${63 - 55 * ease(time, 1310, 1800)}% 0`
    light.style.opacity = String(
      0.62 * ease(time, 1310, 1390) * (1 - ease(time, 1730, 1800)),
    )
    const lift = ease(time, 1800, 2080)
    tagline.style.opacity = String(lift * (1 - ease(time, 2300, 2500)))
    tagline.style.transform = `translateY(${(1 - lift) * 9}px)`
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
    let frame = 0
    window.addEventListener('keydown', skip)
    motion.addEventListener('change', finish)
    function play(element: HTMLButtonElement, destination: HTMLImageElement) {
      destination.dataset.introTarget = ''
      const start = performance.now()
      const render = createSequence(element, destination)
      const tick = (now: number) => {
        const time = now - start
        if (time >= duration || (time >= 1100 && !destination.naturalWidth)) {
          finish()
          return
        }
        render(time)
        frame = requestAnimationFrame(tick)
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
      window.removeEventListener('keydown', skip)
      motion.removeEventListener('change', finish)
      document.documentElement.style.removeProperty('--intro-rise')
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
        {Array.from({ length: 22 }, (_, i) => (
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
        <span className="intro-light" />
        <span className="intro-tagline">Every Mood Deserves a Story</span>
      </span>
    </button>
  ) : null
}
