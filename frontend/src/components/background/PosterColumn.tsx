import { memo, type CSSProperties } from 'react'
import {
  background,
  columns,
  fallbackPoster,
  type WallLayout,
} from './backgroundConfig'

type Props = {
  side: keyof typeof columns
  depth: 'outer' | 'inner'
  layout: WallLayout
}

export const PosterColumn = memo(function PosterColumn({
  side,
  depth,
  layout,
}: Props) {
  const { posters, direction, phase } = columns[side][depth]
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
            {posters.map((src) => (
              <img
                key={src}
                src={src}
                alt=""
                width={layout.posterWidth}
                height={layout.posterWidth * 1.5}
                fetchPriority="low"
                decoding="async"
                onError={({ currentTarget }) => {
                  if (currentTarget.getAttribute('src') !== fallbackPoster) {
                    currentTarget.src = fallbackPoster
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
