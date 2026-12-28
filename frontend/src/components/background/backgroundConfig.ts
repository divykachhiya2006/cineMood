const rockstar = '/rockstar-catalog-poster.png'
const holdovers =
  'https://images.justwatch.com/poster/309896363/s332/the-holdovers.jpg'
const paris =
  'https://images.justwatch.com/poster/176292253/s332/midnight-in-paris.jpg'
const sunshine =
  'https://images.justwatch.com/poster/195048302/s332/miss-sunshine.jpg'
const bear = 'https://images.justwatch.com/poster/346903971/s332/the-bear.jpg'
const hotel =
  'https://images.justwatch.com/poster/131734409/s332/the-grand-budapest-hotel.jpg'
const mitty =
  'https://images.justwatch.com/poster/244771434/s332/the-secret-life-of-walter-mitty.jpg'
const paddington =
  'https://images.justwatch.com/poster/262928685/s332/paddington-2.jpg'

export const fallbackPoster = rockstar

export const columns = {
  left: {
    outer: {
      posters: [holdovers, rockstar, sunshine, paris],
      direction: 'normal',
      phase: 0.03,
    },
    inner: {
      posters: [hotel, bear, paddington, mitty],
      direction: 'reverse',
      phase: 0.42,
    },
  },
  right: {
    inner: {
      posters: [paris, sunshine, holdovers, rockstar],
      direction: 'normal',
      phase: 0.12,
    },
    outer: {
      posters: [bear, hotel, mitty, paddington],
      direction: 'reverse',
      phase: 0.21,
    },
  },
} as const

export const lighting: Record<string, string> = {
  default: '#FF7043',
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
  const step = posterWidth * 1.5 + background.gap
  // Allow for tilt and parallax above and below the viewport, including portrait screens.
  const sequences = Math.ceil(
    (window.innerHeight + 160) / (step * columns.left.outer.posters.length),
  )
  return {
    mobile,
    tablet,
    posterWidth,
    sequences,
    double: width > 1100,
    edgeOpacity: mobile ? 0.13 : tablet ? 0.26 : background.outer.opacity,
  }
}

export type WallLayout = ReturnType<typeof wallLayout>
