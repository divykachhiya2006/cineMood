import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { IntroAnimation } from './IntroAnimation'

function Site() {
  return (
    <>
      <img alt="CineMood" src="/cinemood-logo.png" />
      <IntroAnimation target="img" />
    </>
  )
}

beforeEach(() => {
  vi.useFakeTimers()
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  // Simulate a suspended tab with no animation frames.
  vi.stubGlobal(
    'requestAnimationFrame',
    vi.fn(() => 1),
  )
  vi.stubGlobal('cancelAnimationFrame', vi.fn())
})

afterEach(() => {
  vi.useRealTimers()
})

it('releases the navbar after three seconds even if no frames arrive', () => {
  render(<Site />)
  expect(screen.getByAltText('CineMood')).toHaveAttribute('data-intro-target')
  act(() => vi.advanceTimersByTime(3000))
  expect(screen.queryByRole('button')).toBeNull()
  expect(screen.getByAltText('CineMood')).not.toHaveAttribute(
    'data-intro-target',
  )
  expect(cancelAnimationFrame).toHaveBeenCalled()
})

it.each(['click', 'Escape', 'Tab'])(
  'skips on %s and stays dismissed on rerender',
  (action) => {
    const { rerender } = render(<Site />)
    const skip = screen.getByRole('button', { name: 'Skip intro' })
    if (action === 'click') fireEvent.click(skip)
    else fireEvent.keyDown(window, { key: action })
    rerender(<Site />)
    expect(screen.queryByRole('button')).toBeNull()
    expect(screen.getByAltText('CineMood')).not.toHaveAttribute(
      'data-intro-target',
    )
    expect(vi.getTimerCount()).toBe(0)
  },
)

it('bypasses the animation with reduced motion', () => {
  vi.stubGlobal('matchMedia', () => ({ matches: true }))
  render(<Site />)
  expect(screen.queryByRole('button')).toBeNull()
  expect(requestAnimationFrame).not.toHaveBeenCalled()
})

it('dismisses immediately without a destination', () => {
  render(<IntroAnimation target=".missing" />)
  expect(screen.queryByRole('button')).toBeNull()
})

it('stops scheduling SVG frames once the fold settles', () => {
  render(<Site />)
  const logo = screen.getByAltText('CineMood')
  Object.defineProperty(logo, 'naturalWidth', { value: 1056 })
  const frames = vi.mocked(requestAnimationFrame)
  function tick(time: number) {
    const callback = frames.mock.lastCall![0]
    frames.mockClear()
    act(() => callback(time))
  }

  tick(0)
  tick(800)
  expect(frames).toHaveBeenCalledOnce()
  tick(1200)
  expect(frames).not.toHaveBeenCalled()
  expect(screen.getByRole('button', { name: 'Skip intro' })).toBeVisible()
  act(() => vi.advanceTimersByTime(3000))
  expect(screen.queryByRole('button')).toBeNull()
})
