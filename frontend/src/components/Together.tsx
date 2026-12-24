import { Heart, Users, UserRound, Plus, Minus, Check } from 'lucide-react'
import { vibes, vibeLabel, type Party } from '../lib/party'
import type { CSSProperties } from 'react'
import './together.css'

const modes = [
  { value: 'solo', label: 'Solo', Icon: UserRound },
  { value: 'partner', label: 'Couple', Icon: Heart },
  { value: 'friends', label: 'Friends', Icon: Users },
] as const

type Props = { party: Party; change: (p: Party) => void }
export function ModePicker({ party, change }: Props) {
  return (
    <div className="mode-picker" role="group" aria-label="Viewing mode">
      {modes.map(({ value, label, Icon }) => (
        <button
          type="button"
          key={value}
          aria-pressed={party.mode === value}
          onClick={() => {
            if (value === party.mode) return
            const count = value === 'friends' ? 3 : 2
            change({
              mode: value,
              votes: Array.from({ length: count }, () => ''),
              active: 0,
            })
          }}
        >
          <Icon size={16} aria-hidden="true" />
          {label}
        </button>
      ))}
    </div>
  )
}

export function Together({ party, change }: Props) {
  const { mode, votes, active } = party
  const couple = mode === 'partner'
  const person = (i: number) =>
    i === 0 ? 'You' : couple ? 'Partner' : 'Friend ' + i
  function pick(value: string) {
    const next = votes.map((vote, i) => (i === active ? value : vote))
    const empty = next.indexOf('')
    change({ ...party, votes: next, active: empty < 0 ? active : empty })
  }
  return (
    <section>
      <h1>
        {couple ? (
          <>
            A pick for <span>two</span>
          </>
        ) : (
          <>
            Picks for the <span>crew</span>
          </>
        )}
      </h1>
      <p>
        Take turns choosing one vibe each. We’ll blend your choices into one
        list.
      </p>
      <div className="party-panel">
        <div className="party-top">
          <strong>{couple ? 'Date night' : 'Movie night'}</strong>
          {couple ? (
            <Heart size={18} color="#ff927c" aria-hidden="true" />
          ) : (
            <div className="party-size">
              <button
                type="button"
                aria-label="Remove last friend"
                disabled={votes.length === 2}
                onClick={() =>
                  change({
                    ...party,
                    votes: votes.slice(0, -1),
                    active: Math.min(active, votes.length - 2),
                  })
                }
              >
                <Minus size={16} />
              </button>
              {votes.length} people
              <button
                type="button"
                aria-label="Add friend"
                disabled={votes.length >= 6}
                onClick={() =>
                  change({
                    ...party,
                    votes: [...votes, ''],
                    active: votes.length,
                  })
                }
              >
                <Plus size={16} />
              </button>
            </div>
          )}
        </div>
        <div
          className="seats"
          style={
            {
              '--columns': votes.length === 3 || votes.length > 4 ? 3 : 2,
            } as CSSProperties
          }
        >
          {votes.map((vote, i) => (
            <button
              key={i}
              type="button"
              aria-pressed={i === active}
              onClick={() => change({ ...party, active: i })}
            >
              <span>
                {vote ? <Check size={16} aria-hidden="true" /> : i + 1}
              </span>
              <div>
                {person(i)}
                <small>{vibeLabel(vote) || 'Choose a vibe'}</small>
              </div>
            </button>
          ))}
        </div>
        <h2 className="turn" aria-live="polite">
          {votes.every(Boolean)
            ? 'Everyone’s in!'
            : active === 0
              ? 'Your turn'
              : person(active) + '’s turn'}{' '}
          <span>
            {votes.filter(Boolean).length} of {votes.length} ready
          </span>
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 sm:gap-3">
          {vibes.map(({ value, label, Icon, color }) => (
            <button
              className="vibe"
              type="button"
              style={{ '--ink': color } as CSSProperties}
              key={value}
              aria-pressed={votes[active] === value}
              onClick={() => pick(value)}
            >
              <Icon size={22} aria-hidden="true" />
              {label}
            </button>
          ))}
        </div>
      </div>
    </section>
  )
}
