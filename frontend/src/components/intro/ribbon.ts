// Coordinates follow the 1056 × 174 transparent navbar artwork.
export function ease(time: number, start: number, end: number) {
  const t = Math.max(0, Math.min(1, (time - start) / (end - start)))
  return t * t * (3 - 2 * t)
}

const quarter = Math.PI / 2
const radius = 43
const arc = radius * quarter
const top = 94
const lowerBend = top + arc + 32
const length = lowerBend + arc + 98

// Walk backwards from the leading edge. Two quarter turns wind the free
// end around the C. Sample BOTH edges so the film can turn edge-on in flight.
function film(time: number, reach: number) {
  const enter = 1 - ease(time, 400, 760)
  const first = ease(time, 620, 845)
  const second = ease(time, 755, 990)
  const free = 1 - first
  const trail = length + 500 * (1 - ease(time, 510, 765))
  const segments = Math.ceil(trail / 6)
  const step = trail / segments
  let x = 165 - reach * enter
  let y = 28 + 55 * enter
  const seam = ease(time, 680, 760)
  const outer = [],
    inner = [],
    holes = [],
    farHoles = []

  function heading(s: number) {
    const wave = free * 0.46 * Math.sin(s / 91 - time / 110)
    return (
      wave +
      first * Math.min(quarter, Math.max(0, (s - top) / radius)) +
      second * Math.min(quarter, Math.max(0, (s - lowerBend) / radius))
    )
  }

  for (let i = 0; i <= segments; i++) {
    const s = i * step
    if (i > 0) {
      const angle = heading(s - step / 2)
      x -= step * Math.cos(angle)
      y += step * Math.sin(angle)
    }
    const angle = heading(s)
    const twist = Math.sin((s - (time - 560) * 1.4) / 155)
    const width = 26.5 * (1 - 0.91 * free * twist ** 4 * ease(s, 20, 120))
    const point = (offset: number, dx = 0, dy = 0) =>
      `${(x - Math.sin(angle) * offset + dx).toFixed(1)},${(y - Math.cos(angle) * offset + dy).toFixed(1)}`

    // Shear the last 60 units of film into the diagonal crease.
    const shear = seam * Math.max(0, 1 - s / 60)
    outer.push(point(width, 17 * shear, 6 * shear ** 6))
    inner.push(point(-width, -28 * shear))
    holes.push(point(width * 0.35))
    farHoles.push(point(-width * 0.65))
  }

  return {
    outline: 'M' + outer.join(' ') + ' ' + inner.reverse().join(' ') + 'Z',
    perforations: 'M' + holes.join(' '),
    reverse: 'M' + farHoles.join(' '),
  }
}

export function ribbonAnimator(svg: SVGSVGElement) {
  const shape = svg.querySelector('#film')!
  const holes = svg.querySelector('#holes')!
  const reverse = svg.querySelector('#reverse')!
  const sheen = svg.querySelector('#sheen')!
  const fold = svg.querySelector('#fold')!
  const rise = svg.querySelector('#rise')!
  const leg = svg.querySelector('#leg')!

  return (time: number, reach: number) => {
    const strip = film(time, reach)
    shape.setAttribute('d', strip.outline)
    holes.setAttribute('d', strip.perforations)
    reverse.setAttribute('d', strip.reverse)
    reverse.setAttribute('opacity', String(1 - ease(time, 620, 790)))
    holes.setAttribute('opacity', String(1 - ease(time, 996, 1130)))
    holes.setAttribute(
      'stroke-dashoffset',
      String(105 * (1 - ease(time, 400, 915)) - 11),
    )
    sheen.setAttribute('x', String(-500 + 870 * ease(time, 500, 1200)))

    // Each crease opens the next face, starting with the shadowed diagonal.
    const a = ease(time, 760, 915)
    fold.setAttribute(
      'd',
      `M136 54 L181 7 L${181 + a * 57} ${7 + a * 58} L${181 + a * 46} ${7 + a * 69} L${136 + a * 22} ${54 + a * 22}Z`,
    )
    const b = ease(time, 910, 1080)
    rise.setAttribute(
      'd',
      `M157 75 H227 L${227 + 111 * b} ${75 - 111 * b} V${75 + 70 * ease(time, 910, 990)} H157Z`,
    )
    leg.setAttribute('height', String(174 * ease(time, 1045, 1155)))
  }
}
