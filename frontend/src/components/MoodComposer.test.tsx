import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { MoodComposer } from './MoodComposer'

const props = { prompt: '', edit: vi.fn(), submitting: false, inputError: null }

afterEach(() => vi.useRealTimers())

it('rotates only while empty and idle, and keeps typed text separate', () => {
  vi.useFakeTimers()
  const view = render(<MoodComposer {...props} />)
  const field = screen.getByRole('textbox')
  expect(screen.getByText(/after a long day/)).toBeVisible()
  act(() => vi.advanceTimersByTime(4000))
  fireEvent.focus(field)
  act(() => vi.advanceTimersByTime(8000))
  expect(screen.getByText(/believe in love/)).toBeVisible()
  expect(field).toHaveValue('')
  view.rerender(<MoodComposer {...props} prompt="A rainy night" />)
  fireEvent.blur(field)
  act(() => vi.advanceTimersByTime(8000))
  expect(screen.queryByText(/believe in love/)).toBeNull()
  expect(field).toHaveValue('A rainy night')
})

it('uses native form submission and preserves Shift+Enter and composition', () => {
  const submit = vi.fn()
  render(
    <form
      onSubmit={(event) => {
        event.preventDefault()
        submit()
      }}
    >
      <MoodComposer {...props} prompt="Comedy" />
    </form>,
  )
  const field = screen.getByRole('textbox')
  fireEvent.keyDown(field, { key: 'Enter', shiftKey: true })
  fireEvent.keyDown(field, { key: 'Enter', isComposing: true })
  expect(submit).not.toHaveBeenCalled()
  fireEvent.keyDown(field, { key: 'Enter' })
  fireEvent.click(screen.getByRole('button', { name: 'Get recommendations' }))
  expect(submit).toHaveBeenCalledTimes(2)
})

it('exposes a busy action while processing', () => {
  render(<MoodComposer {...props} submitting />)
  expect(screen.getByRole('button', { busy: true })).toBeDisabled()
})

it('keeps the first example for reduced motion', () => {
  vi.useFakeTimers()
  vi.stubGlobal('matchMedia', () => ({
    matches: true,
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
  }))
  render(<MoodComposer {...props} />)
  act(() => vi.advanceTimersByTime(4000))
  expect(screen.getByText(/after a long day/)).toBeVisible()
})
