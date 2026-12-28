import { useEffect, useRef, type RefObject } from 'react'
import type { WallLayout } from './backgroundConfig'

export function useBackgroundParallax(
  root: RefObject<HTMLDivElement | null>,
  enabled: boolean,
  layout: WallLayout,
) {
  const position = useRef({ x: 0, y: 0 })
  useEffect(() => {
    if (!enabled || !root.current || navigator.maxTouchPoints > 0) return
    const mouse = window.matchMedia('(hover: hover) and (pointer: fine)')
    const layers = Array.from(
      root.current.querySelectorAll<HTMLElement>('[data-parallax]'),
    )
    let frame = 0
    const point = position.current
    let targetX = 0
    let targetY = 0
    let last = 0

    // Ease only while the pointer is moving or settling. Pausing keeps
    // the last transform in place so the wall doesn't jump to centre.
    function apply(now: number) {
      frame = 0
      const amount = 1 - Math.exp(-Math.min(now - last, 50) / 140)
      last = now
      point.x += (targetX - point.x) * amount
      point.y += (targetY - point.y) * amount
      for (const layer of layers) {
        const depth = Number(layer.dataset.parallax) * (layout.tablet ? 0.5 : 1)
        layer.style.transform = `translate3d(${point.x * depth}px, ${point.y * depth}px, 0)`
      }
      if (Math.hypot(targetX - point.x, targetY - point.y) > 0.001) {
        frame = requestAnimationFrame(apply)
      }
    }

    function reset() {
      targetX = targetY = 0
      if (!frame) frame = requestAnimationFrame(apply)
    }

    function move(event: PointerEvent) {
      if (!mouse.matches || event.pointerType !== 'mouse') return
      const x = 1 - (2 * event.clientX) / window.innerWidth
      const y = 1 - (2 * event.clientY) / window.innerHeight
      const scale = Math.max(1, Math.hypot(x, y))
      targetX = x / scale
      targetY = y / scale
      if (!frame) frame = requestAnimationFrame(apply)
    }

    mouse.addEventListener('change', reset)
    window.addEventListener('pointermove', move, { passive: true })
    document.documentElement.addEventListener('pointerleave', reset)
    return () => {
      mouse.removeEventListener('change', reset)
      window.removeEventListener('pointermove', move)
      document.documentElement.removeEventListener('pointerleave', reset)
      cancelAnimationFrame(frame)
    }
  }, [enabled, root, layout])
}
