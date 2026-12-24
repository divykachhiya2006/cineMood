import {
  Heart,
  Smile,
  Coffee,
  Orbit,
  Compass,
  Popcorn,
  Clock3,
  CloudRain,
} from 'lucide-react'
export type Mode = 'solo' | 'partner' | 'friends'
export type Party = { mode: Mode; votes: string[]; active: number }
export const initialParty: Party = { mode: 'solo', votes: [], active: 0 }

export const vibes = [
  { value: 'funny', label: 'Funny', Icon: Smile, color: '#ffc052' },
  { value: 'romantic', label: 'Romantic', Icon: Heart, color: '#ff79ac' },
  { value: 'comforting', label: 'Cozy', Icon: Coffee, color: '#63dfc7' },
  {
    value: 'suspenseful',
    label: 'Suspenseful',
    Icon: Popcorn,
    color: '#b498ff',
  },
  { value: 'adventurous', label: 'Adventure', Icon: Compass, color: '#ff9266' },
  { value: 'emotional', label: 'Emotional', Icon: CloudRain, color: '#72acff' },
  { value: 'nostalgic', label: 'Nostalgic', Icon: Clock3, color: '#edb56a' },
  {
    value: 'mind-bending',
    label: 'Mind-bending',
    Icon: Orbit,
    color: '#79dafa',
  },
]

export const vibeLabel = (value: string) =>
  vibes.find((v) => v.value === value)?.label ?? value
