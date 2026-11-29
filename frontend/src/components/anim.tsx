// Лёгкие анимации без библиотек: появление при прокрутке, подсчёт чисел, заполнение полос.
// Все уважают prefers-reduced-motion.
import { useEffect, useRef, useState, type ReactNode } from 'react'

export const prefersReduced = () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

/** true, когда элемент впервые попал в область видимости. */
export function useInView<T extends Element>(): [React.RefObject<T | null>, boolean] {
  const ref = useRef<T>(null)
  const [seen, setSeen] = useState(false)
  useEffect(() => {
    const el = ref.current
    if (!el || seen) return
    if (prefersReduced() || typeof IntersectionObserver === 'undefined') {
      setSeen(true)
      return
    }
    const io = new IntersectionObserver(
      (es) => {
        if (es.some((e) => e.isIntersecting)) {
          setSeen(true)
          io.disconnect()
        }
      },
      { threshold: 0.15 },
    )
    io.observe(el)
    return () => io.disconnect()
  }, [seen])
  return [ref, seen]
}

/** Плавное появление карточки (снизу вверх) при прокрутке. */
export function Reveal({ children, delay = 0, className = '' }: { children: ReactNode; delay?: number; className?: string }) {
  const [ref, seen] = useInView<HTMLDivElement>()
  return (
    <div ref={ref} className={`reveal ${seen ? 'reveal-in' : ''} ${className}`} style={{ transitionDelay: `${delay}ms` }}>
      {children}
    </div>
  )
}

/** Число, считающее от 0 до value, когда попадает в область видимости. */
export function CountUp({ value, duration = 1100, suffix = '' }: { value: number; duration?: number; suffix?: string }) {
  const [ref, seen] = useInView<HTMLSpanElement>()
  const [v, setV] = useState(0)
  useEffect(() => {
    if (!seen) return
    if (prefersReduced()) {
      setV(value)
      return
    }
    let raf = 0
    const t0 = performance.now()
    const tick = (now: number) => {
      const p = Math.min(1, (now - t0) / duration)
      setV(Math.round(value * (1 - Math.pow(1 - p, 3))))
      if (p < 1) raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [seen, value, duration])
  return (
    <span ref={ref} className="tabular-nums">
      {v}
      {suffix}
    </span>
  )
}

/** Полоса-индикатор, заполняющаяся от 0 до value (0..1). */
export function FillBar({ value, cls, label, text }: { value: number; cls: string; label: string; text: string }) {
  const [ref, seen] = useInView<HTMLDivElement>()
  return (
    <div className="flex items-center gap-3">
      <div ref={ref} className="h-5 flex-1 overflow-hidden rounded-lg bg-slate-100" role="img" aria-label={`${label}: ${text}`}>
        <div className={`fill-bar h-full rounded-lg ${cls}`} style={{ width: seen ? `${Math.max(0, Math.min(1, value)) * 100}%` : '0%' }} />
      </div>
      <span className="w-12 text-right text-sm font-medium tabular-nums text-slate-600">{text}</span>
    </div>
  )
}
