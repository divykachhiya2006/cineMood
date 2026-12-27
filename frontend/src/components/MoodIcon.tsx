import './mood-icon.css'

// Reuse the same cached artwork for clipped moving parts.
const detailCount: Record<string, number> = {
  sad: 1,
  stressed: 1,
  bored: 1,
  adventurous: 1,
  nostalgic: 2,
  curious: 1,
}

export function MoodIcon({ mood }: { mood: string }) {
  const src = `/icons/moods/${encodeURIComponent(mood)}.webp`
  return (
    <span className="mood-icon" data-mood={mood} aria-hidden="true">
      {Array.from({ length: 1 + (detailCount[mood] ?? 0) }, (_, index) => (
        <img
          key={index}
          className={index ? 'detail' : undefined}
          src={src}
          alt=""
          onError={(event) => {
            event.currentTarget.style.visibility = 'hidden'
          }}
        />
      ))}
    </span>
  )
}
