// Обучающий гид поверх экрана: затемнение, подсвечена только нужная область, рука-указатель, подсказка.
// Клики вне подсвеченной области блокируются. Шаги: текст → «Проверить» → результат → книга → листать →
// «Что спросить» → «Отправить застройщику» (+ выбор застройщика в чате).
import { Pointer } from 'lucide-react'
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { useLocation, useNavigate } from 'react-router'
import { useLang } from '../lang'

interface GuideCtx {
  active: boolean
  start: () => void
  stop: () => void
}
const Ctx = createContext<GuideCtx>({ active: false, start: () => {}, stop: () => {} })
export const useGuide = () => useContext(Ctx)

const TOTAL = 7
const q = (sel: string) => document.querySelector<HTMLElement>(sel)

interface Step {
  sel: string
  route: '/' | '/chat'
  done?: () => boolean
  info?: boolean
  example?: boolean
  later?: boolean
}

const STEPS: Step[] = [
  { sel: '#listing', route: '/', example: true, done: () => !!(q('#listing') as HTMLTextAreaElement | null)?.value.trim() },
  { sel: '[data-guide=check-btn]', route: '/', done: () => !!q('[data-guide=risk-card]') },
  { sel: '[data-guide=risk-card]', route: '/', info: true },
  { sel: '[data-guide=book-cover]', route: '/', done: () => !!q('[data-guide=book-pages]') },
  { sel: '[data-guide=book-next]', route: '/', info: true, done: () => Number(q('[data-guide=book-pages]')?.dataset.page ?? 0) >= 2 },
  { sel: '[data-guide=book-ask]', route: '/', done: () => !!q('[data-guide=send-dev]') },
  { sel: '[data-guide=send-dev]', route: '/', later: true },
]
const CHAT_STEP: Step = { sel: '[data-guide=dev-send]', route: '/chat', later: true, done: () => !!q('[data-guide=dev-msg]') }

type Rect = { top: number; left: number; width: number; height: number }

export function GuideProvider({ children }: { children: ReactNode }) {
  const [active, setActive] = useState(false)
  const [step, setStep] = useState(0)
  const [finished, setFinished] = useState(false)
  const start = useCallback(() => {
    setStep(0)
    setFinished(false)
    setActive(true)
  }, [])
  const stop = useCallback(() => {
    setActive(false)
    setFinished(false)
  }, [])
  return (
    <Ctx.Provider value={{ active, start, stop }}>
      {children}
      {active && <GuideOverlay step={step} setStep={setStep} finished={finished} setFinished={setFinished} stop={stop} />}
    </Ctx.Provider>
  )
}

function GuideOverlay({
  step,
  setStep,
  finished,
  setFinished,
  stop,
}: {
  step: number
  setStep: (n: number) => void
  finished: boolean
  setFinished: (v: boolean) => void
  stop: () => void
}) {
  const { t } = useLang()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [rect, setRect] = useState<Rect | null>(null)
  const cur: Step = step === TOTAL - 1 && pathname === '/chat' ? CHAT_STEP : STEPS[step]
  const text = cur === CHAT_STEP ? t.guide.chatStep : t.guide.steps[step]

  // поиск цели, слежение за её положением, автопереход
  useEffect(() => {
    if (finished) return
    let scrolled = false
    const id = window.setInterval(() => {
      const el = q(cur.sel)
      if (el) {
        if (!scrolled) {
          el.scrollIntoView({ block: 'center', behavior: 'smooth' })
          scrolled = true
        }
        const r = el.getBoundingClientRect()
        setRect((p) =>
          p && Math.abs(p.top - r.top) < 1 && Math.abs(p.left - r.left) < 1 && Math.abs(p.width - r.width) < 1 && Math.abs(p.height - r.height) < 1
            ? p
            : { top: r.top, left: r.left, width: r.width, height: r.height },
        )
      } else setRect(null)
      if (cur.done?.()) {
        if (cur === CHAT_STEP) setFinished(true)
        else if (step < TOTAL - 1) setStep(step + 1)
      }
    }, 150)
    return () => window.clearInterval(id)
  }, [cur, step, setStep, finished, setFinished])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && stop()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [stop])

  if (finished) {
    return (
      <div className="fixed inset-0 z-[100] grid place-items-center bg-navy/60 p-4" role="dialog" aria-modal="true" aria-label={t.guide.title}>
        <div className="card-in max-w-md rounded-2xl bg-white p-6 text-center shadow-2xl">
          <p className="text-4xl" aria-hidden>
            🎉
          </p>
          <p className="mt-3 text-xl font-semibold text-navy">{t.guide.done}</p>
          <button
            type="button"
            autoFocus
            onClick={() => {
              stop()
              navigate('/')
            }}
            className="mt-5 min-h-12 rounded-xl bg-navy px-6 font-semibold text-white"
          >
            {t.guide.ok}
          </button>
        </div>
      </div>
    )
  }

  const pad = 8
  const r = rect ? { top: rect.top - pad, left: rect.left - pad, width: rect.width + pad * 2, height: rect.height + pad * 2 } : null
  const vw = window.innerWidth
  const vh = window.innerHeight
  const tipW = Math.min(360, vw - 24)
  const below = r ? r.top + r.height + 190 < vh : true
  const tipTop = r ? (below ? r.top + r.height + 14 : Math.max(12, r.top - 14 - 180)) : vh / 2 - 90
  const tipLeft = r ? Math.min(Math.max(12, r.left + r.width / 2 - tipW / 2), vw - tipW - 12) : (vw - tipW) / 2
  const block = 'fixed z-[100] bg-transparent'

  return (
    <div role="dialog" aria-modal="true" aria-label={t.guide.title}>
      {r ? (
        <>
          {/* блокировка кликов вне подсвеченной области */}
          <div className={block} style={{ top: 0, left: 0, right: 0, height: Math.max(0, r.top) }} />
          <div className={block} style={{ top: r.top + r.height, left: 0, right: 0, bottom: 0 }} />
          <div className={block} style={{ top: r.top, left: 0, width: Math.max(0, r.left), height: r.height }} />
          <div className={block} style={{ top: r.top, left: r.left + r.width, right: 0, height: r.height }} />
          <div className="guide-ring pointer-events-none fixed z-[100] rounded-2xl ring-4 ring-amber-400" style={r} />
          <Pointer
            className="guide-hand pointer-events-none fixed z-[101] h-10 w-10 fill-amber-300 text-navy drop-shadow-lg"
            style={{ top: r.top + r.height - 10, left: Math.min(r.left + r.width - 18, vw - 48) }}
            aria-hidden
          />
        </>
      ) : (
        <div className="fixed inset-0 z-[100] bg-navy/60" />
      )}

      <div className="card-in fixed z-[102] rounded-2xl bg-white p-4 shadow-2xl ring-1 ring-black/5" style={{ top: tipTop, left: tipLeft, width: tipW }} aria-live="polite">
        <div className="flex items-center justify-between gap-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-amber">
            {t.guide.progress.replace('{n}', String(step + 1)).replace('{total}', String(TOTAL))}
          </p>
          <button type="button" onClick={stop} className="min-h-9 rounded-lg px-2 text-sm text-slate-500 hover:bg-slate-100">
            {t.guide.skip}
          </button>
        </div>
        <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-slate-100">
          <div className="h-full rounded-full bg-amber transition-all" style={{ width: `${((step + 1) / TOTAL) * 100}%` }} />
        </div>
        <p className="mt-3 text-base text-slate-900">{text}</p>
        <div className="mt-3 flex flex-wrap justify-end gap-2">
          {cur.example && (
            <button
              type="button"
              onClick={() => window.dispatchEvent(new CustomEvent('adal-guide-example'))}
              className="min-h-10 rounded-xl bg-amber-500 px-4 text-sm font-semibold text-navy"
            >
              {t.guide.example}
            </button>
          )}
          {cur.later && (
            <button type="button" onClick={() => setFinished(true)} className="min-h-10 rounded-xl border border-slate-300 px-4 text-sm font-semibold text-slate-700">
              {t.guide.later}
            </button>
          )}
          {cur.info && (
            <button type="button" onClick={() => setStep(Math.min(step + 1, TOTAL - 1))} className="min-h-10 rounded-xl bg-navy px-4 text-sm font-semibold text-white">
              {t.guide.next}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
