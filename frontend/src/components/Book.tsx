// Книга Adal Kodeks: обложка → 9 страниц Кодекса → «Что это значит» → «Что спросить у продавца».
// Перелистывание — CSS 3D (без библиотек), свайп на телефоне, стрелки на клавиатуре, prefers-reduced-motion.
import { BookOpen, ChevronLeft, ChevronRight, List, MessageCircleQuestion, Send, X } from 'lucide-react'
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useNavigate } from 'react-router'
import type { CodexItem } from '../codex'
import { useLang } from '../lang'
import type { CheckResult, Evidence } from '../types'
import { CodexItemBody, MediaBlock, RegistryCard, StatusIcon } from './CodexParts'
import { EvidenceDetail, HighlightedText } from './Evidence'
import { Logo } from './Logo'
import { RISK_STYLE, RiskIcon } from './risk'

const reducedMotion = () => typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
export const supports3d = () => typeof CSS !== 'undefined' && CSS.supports?.('transform-style', 'preserve-3d') && CSS.supports('perspective', '1px')

type Tab = 'registry' | 'quote' | 'calc' | 'news' | 'lookup'

function whyText(item: CodexItem, t: ReturnType<typeof useLang>['t']): string {
  const w = t.book.why
  if (item.status === 'ok') return item.key === 'price_ok' ? w.okPrice : w.ok
  if (item.status === 'found') return item.key === 'developer_match' ? w.foundDeveloper : item.key === 'price_ok' ? w.foundPrice : w.found
  return w[item.status]
}

const REG_KEYS = new Set(['identified', 'not_completed', 'basis', 'developer_match'])

function CodexPage({ item, n, result }: { item: CodexItem; n: number; result: CheckResult }) {
  const { t } = useLang()
  const reg = result.registry
  const quote = item.evidence.find((e): e is Extract<Evidence, { type: 'text' }> => e.type === 'text')
  const calc = item.evidence.find((e) => e.type === 'calculation')
  const lookup = item.evidence.find((e) => e.type === 'lookup')
  const tabs: Tab[] = []
  if (reg && (REG_KEYS.has(item.key) || item.evidence.some((e) => e.type === 'registry')) && item.status !== 'na') tabs.push('registry')
  if (quote) tabs.push('quote')
  if (calc) tabs.push('calc')
  if (lookup) tabs.push('lookup')
  if (result.media.length) tabs.push('news')
  const [tab, setTab] = useState<Tab | null>(tabs[0] ?? null)

  return (
    <div className="flex h-full flex-col">
      <p className="text-xs font-semibold uppercase tracking-widest text-amber">{t.book.item.replace('{n}', String(n))}</p>
      <h3 className="mt-1 text-2xl font-bold text-navy">{t.codex[item.key]}</h3>
      <div className="mt-4 flex items-center gap-3">
        <StatusIcon status={item.status} size="h-12 w-12 text-2xl" />
        <p className="text-lg font-semibold text-slate-800">{t.cx.status[item.status]}</p>
      </div>
      <div className="mt-4 rounded-xl bg-amber-soft/60 px-4 py-3">
        <p className="text-xs font-semibold uppercase tracking-wide text-amber">{t.book.whyTitle}</p>
        <p className="mt-1 text-base text-slate-800">{whyText(item, t)}</p>
      </div>

      {tabs.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2" role="tablist">
          {tabs.map((k) => (
            <button
              key={k}
              type="button"
              role="tab"
              aria-selected={tab === k}
              onClick={() => setTab(tab === k ? null : k)}
              className={`min-h-10 rounded-xl px-3 text-sm font-semibold transition ${
                tab === k ? 'bg-navy text-white shadow' : 'border border-navy/30 text-navy hover:bg-brand-soft'
              }`}
            >
              {t.book.tabs[k]}
            </button>
          ))}
        </div>
      )}

      <div className="mt-3 space-y-3">
        {tab === 'registry' && reg && <RegistryCard reg={reg} checkedAt={result.checkedAt} />}
        {tab === 'quote' && quote && (
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <HighlightedText text={result.listing.text} quotes={[quote.quote]} active={quote.quote} />
            {result.llmFlags.includes(quote.flag) && (
              <p className="mt-2 inline-flex rounded-full bg-violet-50 px-3 py-1 text-xs font-semibold text-violet-800">✦ {t.result.aiFound}</p>
            )}
          </div>
        )}
        {tab === 'calc' && calc && <EvidenceDetail ev={calc} showFlag={false} />}
        {tab === 'lookup' && lookup && <EvidenceDetail ev={lookup} showFlag={false} />}
        {tab === 'news' && <MediaBlock media={result.media} />}
        {tabs.length === 0 && <CodexItemBody item={item} result={result} />}
        {tabs.length > 0 && (item.status === 'unknown' || item.status === 'absent') && (
          <p className="rounded-xl border border-dashed border-slate-300 bg-white/70 px-3 py-2 text-sm text-slate-700">
            {t.cx.noEvidence.replace('{what}', t.cx.clarify[item.key])}
          </p>
        )}
      </div>
    </div>
  )
}

function PageFrame({ children, n, total }: { children: ReactNode; n: number; total: number }) {
  const { t } = useLang()
  return (
    <div className="book-page flex min-h-[34rem] flex-col p-6 pl-8 sm:p-8 sm:pl-10">
      <div className="flex-1">{children}</div>
      <div className="mt-6 border-t border-amber-900/10 pt-3 text-xs text-slate-500">
        <p>{t.aiDisclaimer}</p>
        <p className="mt-1 text-right font-medium">{t.book.page.replace('{n}', String(n)).replace('{total}', String(total))}</p>
      </div>
    </div>
  )
}

export function CodexBook({
  result,
  codex,
  summary,
  questions,
  onAskAi,
  onList,
}: {
  result: CheckResult
  codex: CodexItem[]
  summary: string
  questions: string[]
  onAskAi: (q: string) => void
  onList: () => void
}) {
  const { t } = useLang()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const [opening, setOpening] = useState(false)
  const [idx, setIdx] = useState(0)
  const [flip, setFlip] = useState<{ from: number; dir: 1 | -1 } | null>(null)
  const touchX = useRef<number | null>(null)
  const timer = useRef<number | undefined>(undefined)
  const risk = result.prediction.risk

  const pages: ReactNode[] = useMemo(() => {
    const qs = questions.slice(0, 5)
    return [
      ...codex.map((item, i) => <CodexPage key={item.key} item={item} n={i + 1} result={result} />),
      <div key="meaning">
        <h3 className="text-2xl font-bold text-navy">{t.book.meaningTitle}</h3>
        <p className="mt-4 text-lg text-slate-800">{summary}</p>
        <div className="mt-6 rounded-2xl border border-navy/15 bg-white/70 p-4">
          <p className="font-semibold text-navy">{t.book.howTitle}</p>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-slate-700">
            {t.book.how.map((h) => (
              <li key={h}>{h}</li>
            ))}
          </ul>
        </div>
        <p className="mt-4 text-sm text-slate-600">⚖ {t.cx.lawRef}</p>
      </div>,
      <div key="ask">
        <h3 className="text-2xl font-bold text-navy">{t.book.askTitle}</h3>
        <ol className="mt-4 space-y-3">
          {qs.map((q, i) => (
            <li key={q} className="rounded-2xl border border-slate-200 bg-white p-4">
              <p className="text-base text-slate-900">
                <span className="mr-2 font-bold text-amber">{i + 1}.</span>
                {q}
              </p>
              <div className="mt-3 flex flex-wrap gap-2">
                <button
                  type="button"
                  data-guide="send-dev"
                  onClick={() => navigate('/chat', { state: { complexId: result.prediction.complex_id, question: q } })}
                  className="inline-flex min-h-10 items-center gap-2 rounded-xl bg-navy px-3 text-sm font-semibold text-white hover:bg-brand"
                >
                  <Send className="h-4 w-4" aria-hidden /> {t.book.sendDev}
                </button>
                <button
                  type="button"
                  onClick={() => onAskAi(q)}
                  className="inline-flex min-h-10 items-center gap-2 rounded-xl border border-violet-300 px-3 text-sm font-semibold text-violet-700 hover:bg-violet-50"
                >
                  <MessageCircleQuestion className="h-4 w-4" aria-hidden /> {t.book.askAi}
                </button>
              </div>
            </li>
          ))}
        </ol>
      </div>,
    ]
  }, [codex, questions, result, summary, t, navigate, onAskAi])

  const total = pages.length
  const go = (n: number) => {
    if (n < 0 || n >= total || n === idx || flip) return
    if (reducedMotion()) {
      setIdx(n)
      return
    }
    setFlip({ from: idx, dir: n > idx ? 1 : -1 })
    setIdx(n)
    window.clearTimeout(timer.current)
    timer.current = window.setTimeout(() => setFlip(null), 600)
  }
  useEffect(() => () => window.clearTimeout(timer.current), [])

  const openBook = () => {
    if (reducedMotion()) {
      setOpen(true)
      return
    }
    setOpening(true)
    window.setTimeout(() => {
      setOpening(false)
      setOpen(true)
    }, 650)
  }

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement)?.closest('input, textarea')) return
      if (e.key === 'ArrowRight') go(idx + 1)
      if (e.key === 'ArrowLeft') go(idx - 1)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  if (!open) {
    return (
      <div className="book-stage mx-auto max-w-xl">
        <button
          type="button"
          data-guide="book-cover"
          onClick={openBook}
          aria-label={t.book.open}
          className={`book-cover block w-full p-5 text-left text-white ${opening ? 'cover-opening' : 'transition hover:-translate-y-1'}`}
        >
          <div className="book-cover-frame flex min-h-[26rem] flex-col items-center justify-center gap-5 p-6 text-center">
            <Logo className="h-20 w-20 drop-shadow-lg" />
            <p className="font-serif text-4xl font-bold tracking-wide text-amber-100">Adal Kodeks</p>
            <p className="text-xl font-semibold text-white">{result.registry?.name ?? t.result.objectUnknown}</p>
            <div className="flex flex-col items-center gap-1">
              <span className="text-xs uppercase tracking-widest text-amber-100/80">{t.book.coverResult}</span>
              <span className={`inline-flex items-center gap-2 rounded-full px-4 py-1.5 text-base font-bold shadow ${RISK_STYLE[risk].chip}`}>
                <RiskIcon risk={risk} className="h-5 w-5" />
                {t.risk.labels[risk]}
              </span>
            </div>
            <span className="mt-2 inline-flex items-center gap-2 rounded-full bg-black/25 px-4 py-2 text-sm text-amber-50">
              <BookOpen className="h-4 w-4" aria-hidden /> {t.book.tapToOpen}
            </span>
          </div>
        </button>
      </div>
    )
  }

  const base = flip && flip.dir === -1 ? flip.from : idx
  const leaf = flip ? (flip.dir === 1 ? flip.from : idx) : null

  return (
    <div className="mx-auto max-w-3xl">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <p className="text-sm text-slate-600">{t.book.swipeHint}</p>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            data-guide="book-ask"
            onClick={() => go(total - 1)}
            className="inline-flex min-h-10 items-center gap-2 rounded-xl bg-amber-500 px-3 text-sm font-semibold text-navy hover:bg-amber-400"
          >
            <MessageCircleQuestion className="h-4 w-4" aria-hidden /> {t.bookAsk}
          </button>
          <button type="button" onClick={onList} className="inline-flex min-h-10 items-center gap-2 rounded-xl border border-slate-300 bg-white px-3 text-sm font-medium text-slate-700">
            <List className="h-4 w-4" aria-hidden /> {t.book.asList}
          </button>
          <button
            type="button"
            onClick={() => {
              setOpen(false)
              setIdx(0)
            }}
            className="inline-flex min-h-10 items-center gap-2 rounded-xl border border-slate-300 bg-white px-3 text-sm font-medium text-slate-700"
          >
            <X className="h-4 w-4" aria-hidden /> {t.book.close}
          </button>
        </div>
      </div>

      <div
        className="book-stage"
        data-guide="book-pages"
        data-page={idx}
        onTouchStart={(e) => (touchX.current = e.touches[0].clientX)}
        onTouchEnd={(e) => {
          if (touchX.current === null) return
          const dx = e.changedTouches[0].clientX - touchX.current
          touchX.current = null
          if (dx < -50) go(idx + 1)
          else if (dx > 50) go(idx - 1)
        }}
      >
        <PageFrame n={base + 1} total={total}>
          {pages[base]}
        </PageFrame>
        {leaf !== null && flip && (
          <div className={`leaf ${flip.dir === 1 ? 'leaf-next' : 'leaf-prev'}`} aria-hidden>
            <PageFrame n={leaf + 1} total={total}>
              {pages[leaf]}
            </PageFrame>
          </div>
        )}
      </div>

      <div className="mt-4 flex items-center justify-between gap-3">
        <button
          type="button"
          onClick={() => go(idx - 1)}
          disabled={idx === 0}
          className="inline-flex min-h-12 items-center gap-1 rounded-xl border border-navy/30 bg-white px-4 font-semibold text-navy disabled:opacity-40"
        >
          <ChevronLeft className="h-5 w-5" aria-hidden /> {t.book.prev}
        </button>
        <div className="hidden gap-1.5 sm:flex" aria-hidden>
          {pages.map((_, i) => (
            <button
              key={i}
              type="button"
              tabIndex={-1}
              onClick={() => go(i)}
              className={`h-2.5 rounded-full transition-all ${i === idx ? 'w-6 bg-amber' : 'w-2.5 bg-slate-300 hover:bg-slate-400'}`}
            />
          ))}
        </div>
        <button
          type="button"
          data-guide="book-next"
          onClick={() => go(idx + 1)}
          disabled={idx === total - 1}
          className="inline-flex min-h-12 items-center gap-1 rounded-xl bg-navy px-4 font-semibold text-white disabled:opacity-40"
        >
          {t.book.next} <ChevronRight className="h-5 w-5" aria-hidden />
        </button>
      </div>
    </div>
  )
}
