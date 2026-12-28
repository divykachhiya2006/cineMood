import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { CinematicBackground } from './CinematicBackground'
import posterPaths from './catalogPosters.json'

afterEach(() => {
  localStorage.removeItem('cinemood-background-paused')
})

it('keeps the same artwork mounted through mood changes and deselection', () => {
  const { container, rerender } = render(<CinematicBackground mood="" />)
  const artwork = container.querySelector('img')
  const glow = () =>
    Array.from(
      container.querySelectorAll<HTMLElement>('.cinema-light > div'),
    ).find((layer) => Number(layer.style.opacity) > 0)
  expect(artwork?.closest('[aria-hidden="true"]')).toBeTruthy()
  expect(glow()).toHaveStyle({ color: '#65707C' })
  rerender(<CinematicBackground mood="sad" />)
  expect(glow()).toHaveStyle({ color: '#538BFF' })
  rerender(<CinematicBackground mood="" />)
  expect(glow()).toHaveStyle({ color: '#65707C' })
  expect(container.querySelector('img')).toBe(artwork)
})

it('remembers a pause across visits and keeps it separate from tab visibility', () => {
  const pause = () =>
    screen.getByRole('button', { name: 'Pause background motion' })
  const resume = () =>
    screen.getByRole('button', { name: 'Resume background motion' })
  const first = render(<CinematicBackground mood="" />)
  fireEvent.click(pause())
  first.unmount()
  const { container } = render(<CinematicBackground mood="" />)
  const wall = container.querySelector('.edges')
  expect(wall).toHaveAttribute('data-moving', 'false')
  const hidden = vi.spyOn(document, 'hidden', 'get').mockReturnValue(true)
  fireEvent(document, new Event('visibilitychange'))
  fireEvent.click(resume())
  expect(wall).toHaveAttribute('data-moving', 'false')
  hidden.mockReturnValue(false)
  fireEvent(document, new Event('visibilitychange'))
  expect(wall).toHaveAttribute('data-moving', 'true')
  expect(pause()).toBeVisible()
})

it('allows session control even without local storage', () => {
  vi.stubGlobal('localStorage', undefined)
  try {
    render(<CinematicBackground mood="" />)
    fireEvent.click(
      screen.getByRole('button', { name: 'Pause background motion' }),
    )
    expect(
      screen.getByRole('button', { name: 'Resume background motion' }),
    ).toBeVisible()
  } finally {
    vi.unstubAllGlobals()
  }
})

it('keeps static artwork under reduced motion', () => {
  const media = window.matchMedia('(prefers-reduced-motion: reduce)')
  vi.stubGlobal('matchMedia', () => ({ ...media, matches: true }))
  const { container } = render(<CinematicBackground mood="" />)
  expect(screen.queryByRole('button')).toBeNull()
  expect(container.querySelector('img')).toBeInTheDocument()
  expect(container.querySelector('.edges')).toHaveAttribute(
    'data-moving',
    'false',
  )
})

it.each([1536, 1024, 390])(
  'uses the 40 distinct catalog posters at width %i',
  (width) => {
    vi.stubGlobal('innerWidth', width)
    const { container } = render(<CinematicBackground mood="" />)
    const tracks = container.querySelectorAll('.cinema-track')
    expect(tracks).toHaveLength(width > 1100 ? 4 : 2)
    const images = Array.from(
      container.querySelectorAll<HTMLImageElement>(
        '.cinema-sequence:first-child img',
      ),
    )
    const base = 'https://image.tmdb.org/t/p/' + (width < 768 ? 'w185' : 'w342')
    expect(images).toHaveLength(40)
    expect(new Set(images.map((img) => img.src))).toEqual(
      new Set(posterPaths.map((path) => base + path)),
    )
    expect(new Set(posterPaths).size).toBe(40)
    for (const track of tracks) {
      const sequences = Array.from(track.children)
      for (const copy of sequences.slice(1)) {
        expect(copy.isEqualNode(sequences[0])).toBe(true)
      }
    }
  },
)

it('retries a missing image once using a different catalog poster', () => {
  const { container } = render(<CinematicBackground mood="" />)
  const image = container.querySelector('img')!
  const original = image.src
  fireEvent.error(image)
  expect(image.src).not.toBe(original)
  expect(posterPaths.some((path) => image.src.endsWith(path))).toBe(true)
  fireEvent.error(image)
  expect(image).not.toBeVisible()
})
