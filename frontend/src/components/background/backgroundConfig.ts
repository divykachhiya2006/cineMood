import posterPaths from './catalogPosters.json'

// Deal the same catalog selection across four desktop tracks or two narrow ones.
// Keep adjacent ranks in different columns and vary the starting frame per visit.
export const columns = {
  left: {
    outer: { index: 0, direction: 'normal', phase: 0.03 },
    inner: { index: 2, direction: 'reverse', phase: 0.42 },
  },
  right: {
    inner: { index: 3, direction: 'normal', phase: 0.12 },
    outer: { index: 1, direction: 'reverse', phase: 0.21 },
  },
} as const

export function initialPosterOffset() {
  return Math.floor(Math.random() * posterPaths.length)
}

export function columnPosters(
  index: number,
  offset: number,
  layout: WallLayout,
) {
  const base = 'https://image.tmdb.org/t/p/' + (layout.mobile ? 'w185' : 'w342')
  const stride = layout.double ? 4 : 2
  return Array.from({ length: layout.postersPerTrack }, (_, row) => {
    const position = (offset + index + row * stride) % posterPaths.length
    return base + posterPaths[position]
  })
}

export const lighting: Record<string, string> = {
  default: '#65707C',
  happy: '#FFB52E',
  sad: '#538BFF',
  romantic: '#FF548D',
  stressed: '#2DD4BF',
  bored: '#A477FF',
  adventurous: '#FF853D',
  nostalgic: '#EBA447',
  curious: '#34D399',
}

export const background = {
  angle: 7,
  gap: 14,
  entranceMs: 1100,
  crossfadeMs: 1000,
  glowOpacity: 0.085,
  outer: { opacity: 0.34, pixelsPerSecond: 14, parallax: 10 },
  inner: { opacity: 0.19, pixelsPerSecond: 10.5, parallax: 5 },
}

export function wallLayout() {
  const width = window.innerWidth
  const mobile = width < 768
  const tablet = width <= 1280
  // Even widths keep the 2:3 artwork and each repeat on whole CSS pixels.
  const posterWidth = mobile
    ? 108
    : Math.min(276, Math.max(144, 2 * Math.round(width * 0.066)))
  const double = width > 1100
  const postersPerTrack = posterPaths.length / (double ? 4 : 2)
  const step = posterWidth * 1.5 + background.gap
  // Allow for tilt and parallax above and below the viewport, including portrait screens.
  const sequences = Math.ceil(
    (window.innerHeight + 160) / (step * postersPerTrack),
  )
  return {
    mobile,
    tablet,
    posterWidth,
    sequences,
    double,
    postersPerTrack,
    edgeOpacity: mobile ? 0.13 : tablet ? 0.26 : background.outer.opacity,
  }
}

export type WallLayout = ReturnType<typeof wallLayout>
