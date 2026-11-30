import { useMemo, useRef, useState } from 'react'
import { invalidQuotes, splitAdvice } from '../api'
import { buildCodex, riskReason, type CodexItem } from '../codex'
import { useLang } from '../lang'
import type { CheckResult, Claim } from '../types'
import { AdalChat, SellerReply } from './AdalChat'
import { CodexBook, supports3d } from './Book'
import { ClaimList, CodexItemBody, fmtDate, Legend, MapButton, MediaBlock, StatusIcon } from './CodexParts'
import { EvidenceDetail, HighlightedText } from './Evidence'
import { NotFoundPanel } from './RequestComplex'
import { RiskCard } from './risk'

function CodexRow({ item, open, onToggle, result }: { item: CodexItem; open: boolean; onToggle: () => void; result: CheckResult }) {
  const { t } = useLang()
  return (
    <li className="rounded-2xl border border-slate-200 bg-white">
      <button type="button" onClick={onToggle} aria-expanded={open} className="flex min-h-14 w-full items-center gap-3 px-4 py-3 text-left">
        <StatusIcon status={item.status} />
        <span className="flex-1">
          <span className="block font-medium text-slate-900">{t.codex[item.key]}</span>
          <span className="block text-sm text-slate-600">{t.cx.status[item.status]}</span>
        </span>
        <svg viewBox="0 0 24 24" className={`h-5 w-5 shrink-0 text-slate-500 transition ${open ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" strokeWidth={2} aria-hidden>
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>
      {open && (
        <div className="expand-in border-t border-slate-100 px-4 py-4">
          <CodexItemBody item={item} result={result} />
        </div>
      )}
    </li>
  )
}

function Questions({ questions }: { questions: string[] }) {
  const { t } = useLang()
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(questions.map((q, i) => `${i + 1}. ${q}`).join('\n'))
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      /* clipboard недоступен */
    }
  }
  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="text-xl font-semibold">{t.result.questionsTitle}</h3>
        <button type="button" onClick={copy} className="min-h-11 rounded-xl border border-brand px-4 font-semibold text-brand hover:bg-brand-soft">
          {copied ? `✓ ${t.result.copied}` : t.result.copy}
        </button>
      </div>
      <ol className="mt-4 list-decimal space-y-2 pl-6 text-lg text-slate-900">
        {questions.map((q) => (
          <li key={q}>{q}</li>
        ))}
      </ol>
    </section>
  )
}

/** Добавляет новые заявления без повторов (по виду и цитате). */
export function mergeClaims(prev: Claim[], add: Claim[]): Claim[] {
  const seen = new Set(prev.map((c) => `${c.kind}|${c.quote}`))
  return [...prev, ...add.filter((c) => !seen.has(`${c.kind}|${c.quote}`))]
}

export function ResultView({ result }: { result: CheckResult }) {
  const { t, lang } = useLang()
  const { listing, prediction, registry } = result
  const codex = useMemo(() => buildCodex(result), [result])
  const [openKey, setOpenKey] = useState<string | null>(null)
  const [evidenceMode, setEvidenceMode] = useState(false)
  const [claims, setClaims] = useState<Claim[]>([])
  const addClaims = (c: Claim[]) => setClaims((prev) => mergeClaims(prev, c))
  const [view, setView] = useState<'book' | 'list'>(() => (supports3d() ? 'book' : 'list'))
  const [seed, setSeed] = useState<{ text: string; n: number } | null>(null)
  const chatRef = useRef<HTMLDivElement>(null)
  const askAi = (q: string) => {
    setSeed((s) => ({ text: q, n: (s?.n ?? 0) + 1 }))
    requestAnimationFrame(() => chatRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }))
  }

  const quotes = prediction.evidence.flatMap((e) => (e.type === 'text' ? [e.quote] : []))
  const openItem = codex.find((c) => c.key === openKey)
  const activeQuote = openItem?.evidence.find((e) => e.type === 'text')
  const bad = invalidQuotes(listing, prediction)

  const advice = lang === 'kk' ? prediction.advice_kk : prediction.advice_ru
  const { summary, questions } = splitAdvice(advice)
  const showMissing =
    prediction.match_status === 'insufficient_data' || prediction.match_status === 'not_found' || prediction.risk === 'insufficient_data'

  return (
    <div className="space-y-6">
      <RiskCard risk={prediction.risk} reason={riskReason(result, t)} />

      {result.llmCalled && (
        <p className="flex flex-wrap items-center gap-2 rounded-2xl border border-violet-200 bg-violet-50 px-5 py-3 text-violet-900">
          <span className="rounded-full bg-violet-600 px-3 py-0.5 text-sm font-semibold text-white">✦ {t.result.aiUsed}</span>
          <span>{result.llmFlags.length ? `${t.result.aiAdded}: ${result.llmFlags.map((f) => t.flags[f]).join(', ')}` : t.result.aiNone}</span>
        </p>
      )}

      <section className="grid gap-3 rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm sm:grid-cols-3">
        <div className="sm:col-span-2">
          <p className="text-sm text-slate-600">{t.result.object}</p>
          <p className="text-lg font-semibold">{registry?.name ?? t.result.objectUnknown}</p>
          {registry && <p className="text-sm text-slate-600">{[registry.developer, prediction.complex_id].filter(Boolean).join(' · ')}</p>}
          <div className="mt-3">
            <MapButton result={result} />
          </div>
        </div>
        <div>
          <p className="text-sm text-slate-600">{t.result.date}</p>
          <p className="text-lg font-semibold">{fmtDate(listing.date)}</p>
          {result.registryDate && <p className="mt-1 text-sm font-medium text-slate-700">{t.cx.registryDate.replace('{date}', fmtDate(result.registryDate))}</p>}
          <p className="mt-1 text-xs text-slate-500">
            {t.result.confidence}: {Math.round(prediction.match_confidence * 100)}%
          </p>
        </div>
      </section>

      {!prediction.complex_id && <NotFoundPanel result={result} />}

      {showMissing && prediction.complex_id && (
        <section className="rounded-2xl border-2 border-dashed border-risk-gray bg-risk-gray-bg p-6">
          <h3 className="text-xl font-semibold">{t.result.missingTitle}</h3>
          {prediction.match_status === 'not_found' && <p className="mt-2 text-slate-700">{t.result.notFoundNote}</p>}
          <ul className="mt-3 space-y-2">
            {result.missing.map((m) => (
              <li key={m} className="flex items-center gap-3 text-lg">
                <span className="grid h-7 w-7 place-items-center rounded-full bg-white font-bold text-risk-gray" aria-hidden>?</span>
                {t.missing[m]}
              </li>
            ))}
          </ul>
        </section>
      )}

      {view === 'book' && (
        <section aria-label={t.result.codexTitle} className="space-y-4">
          <h3 className="text-xl font-semibold">{t.result.codexTitle}</h3>
          <CodexBook result={result} codex={codex} summary={summary} questions={questions} onAskAi={askAi} onList={() => setView('list')} />
          {claims.length > 0 && (
            <div className="mx-auto max-w-3xl rounded-2xl border border-amber-200 bg-white px-4 py-3">
              <p className="mb-2 flex items-center gap-3 font-medium">
                <StatusIcon status="unknown" />
                {t.cx.claimsRow}
              </p>
              <ClaimList claims={claims} />
            </div>
          )}
        </section>
      )}

      {view === 'list' && (
      <section>
        <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
          <div>
            <h3 className="text-xl font-semibold">{t.result.codexTitle}</h3>
            <p className="text-sm text-slate-600">{t.result.codexHint}</p>
          </div>
          <div className="flex flex-wrap gap-2">
          {supports3d() && (
            <button type="button" onClick={() => setView('book')} className="min-h-11 rounded-xl border border-brand px-4 font-semibold text-brand hover:bg-brand-soft">
              📖 {t.book.asBook}
            </button>
          )}
          <button
            type="button"
            onClick={() => setEvidenceMode((v) => !v)}
            aria-pressed={evidenceMode}
            className={`min-h-11 rounded-xl px-4 font-semibold ${evidenceMode ? 'bg-brand text-white' : 'border border-brand text-brand hover:bg-brand-soft'}`}
          >
            {t.result.evidenceMode}
          </button>
          </div>
        </div>

        <div className={evidenceMode ? 'grid gap-6 lg:grid-cols-2' : ''}>
          <div className="space-y-3">
            <Legend />
            <ul className="space-y-2">
              {codex.map((item) => (
                <CodexRow key={item.key} item={item} result={result} open={openKey === item.key} onToggle={() => setOpenKey(openKey === item.key ? null : item.key)} />
              ))}
              {claims.length > 0 && (
                <li className="rounded-2xl border border-amber-200 bg-white px-4 py-3">
                  <p className="mb-2 flex items-center gap-3 font-medium">
                    <StatusIcon status="unknown" />
                    {t.cx.claimsRow}
                  </p>
                  <ClaimList claims={claims} />
                </li>
              )}
            </ul>
            <p className="text-xs text-slate-500">⚖ {t.cx.lawRef}</p>
          </div>

          {evidenceMode && (
            <aside className="space-y-4 lg:sticky lg:top-24 lg:self-start">
              <div className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
                <h4 className="font-semibold">{t.result.evidenceTitle}</h4>
                <p className="mb-3 text-sm text-slate-600">{t.result.evidenceHint}</p>
                <HighlightedText text={listing.text} quotes={quotes} active={activeQuote?.type === 'text' ? activeQuote.quote : null} />
                {bad.length > 0 && <p className="mt-3 text-sm font-semibold text-risk-red">⚠ quote is not a substring: {bad.join(' | ')}</p>}
              </div>
              {prediction.evidence.map((ev, i) => (
                <EvidenceDetail key={i} ev={ev} aiFound={ev.type === 'text' && result.llmFlags.includes(ev.flag)} />
              ))}
            </aside>
          )}
        </div>
      </section>
      )}

      <MediaBlock media={result.media} />

      {view === 'list' && (
      <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
        <h3 className="text-xl font-semibold">{t.result.adviceTitle}</h3>
        {lang === 'en' && <p className="mt-2 inline-block rounded-lg bg-amber-100 px-2 py-1 text-sm font-medium text-amber-900">{t.result.enAdviceNote}</p>}
        <p className="mt-3 text-lg text-slate-800" lang={lang === 'kk' ? 'kk' : 'ru'}>
          {summary}
        </p>
      </section>

      )}

      {view === 'list' && questions.length > 0 && (
        <div lang={lang === 'kk' ? 'kk' : 'ru'}>
          <Questions questions={questions} />
        </div>
      )}

      <SellerReply claims={claims} onClaims={addClaims} />
      <div ref={chatRef} className="scroll-mt-24">
        <AdalChat result={result} claims={claims} onClaims={addClaims} seed={seed} />
      </div>
    </div>
  )
}
