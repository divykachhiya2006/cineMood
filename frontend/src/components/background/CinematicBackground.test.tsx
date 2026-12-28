import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { CinematicBackground } from './CinematicBackground'
import { fallbackPoster } from './backgroundConfig'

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
  expect(glow()).toHaveStyle({ color: '#FF7043' })
  rerender(<CinematicBackground mood="sad" />)
  expect(glow()).toHaveStyle({ color: '#538BFF' })
  rerender(<CinematicBackground mood="" />)
  expect(glow()).toHaveStyle({ color: '#FF7043' })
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

it('uses the local artwork if a remote poster cannot load', () => {
  const { container } = render(<CinematicBackground mood="" />)
  const remote = container.querySelector('img[src^="https:"]')!
  fireEvent.error(remote)
  expect(remote).toHaveAttribute('src', fallbackPoster)
})
