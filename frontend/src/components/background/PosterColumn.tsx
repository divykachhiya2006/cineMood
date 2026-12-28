import { memo, type CSSProperties } from 'react'
import {
  background,
  columns,
  columnPosters,
  type WallLayout,
} from './backgroundConfig'

type Props = {
  side: keyof typeof columns
  depth: 'outer' | 'inner'
  offset: number
  layout: WallLayout
}

export const PosterColumn = memo(function PosterColumn({
  side,
  depth,
  offset,
  layout,
}: Props) {
  const { index, direction, phase } = columns[side][depth]
  const posters = columnPosters(index, offset, layout)
  const { pixelsPerSecond, parallax, opacity } = background[depth]
  const sequenceHeight =
    (layout.posterWidth * 1.5 + background.gap) * posters.length
  const duration = sequenceHeight / pixelsPerSecond
  // One extra full copy covers the wrap, even in a tall window.
  const copies = layout.sequences + (layout.mobile ? 0 : 1)
  const style = {
    '--cycle': `${duration}s`,
    '--phase': `${-phase * duration}s`,
    '--distance': `${-sequenceHeight}px`,
    '--direction': direction,
    opacity: depth === 'outer' ? layout.edgeOpacity : opacity,
  } as CSSProperties

  return (
    <div className="cinema-column" data-parallax={parallax} style={style}>
      <div className="cinema-track">
        {Array.from({ length: copies }, (_, copy) => (
          <div className="cinema-sequence" key={copy}>
            {posters.map((src, row) => (
              <img
                key={src}
                src={src}
                alt=""
                width={layout.posterWidth}
                height={layout.posterWidth * 1.5}
                loading="lazy"
                fetchPriority="low"
                decoding="async"
                onError={({ currentTarget }) => {
                  // Retry once with another catalog poster, never a broken image icon.
                  if (currentTarget.src === src) {
                    currentTarget.src = posters[(row + 3) % posters.length]
                  } else {
                    currentTarget.style.visibility = 'hidden'
                  }
                }}
              />
            ))}
          </div>
        ))}
      </div>
    </div>
  )
})
