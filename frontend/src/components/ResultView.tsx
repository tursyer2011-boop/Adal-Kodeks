import { useMemo, useState } from 'react'
import { invalidQuotes, splitAdvice } from '../api'
import { buildCodex, type CodexItem, type CodexStatus } from '../codex'
import { useLang } from '../lang'
import type { CheckResult, Flag, RegistryRecord } from '../types'
import { EvidenceDetail, HighlightedText, SourceRef } from './Evidence'

const LAW_URL = 'https://adilet.zan.kz/rus/docs/Z1600000486'
import { RiskCard } from './risk'

const STATUS_ICON: Record<CodexStatus, { sym: string; cls: string }> = {
  ok: { sym: '✓', cls: 'bg-risk-green-bg text-risk-green border-risk-green' },
  fail: { sym: '✗', cls: 'bg-risk-red-bg text-risk-red border-risk-red' },
  unknown: { sym: '?', cls: 'bg-risk-gray-bg text-risk-gray border-risk-gray' },
  na: { sym: '—', cls: 'bg-risk-na-bg text-risk-na border-risk-na' },
}

function CodexRow({ item, open, onToggle, llmFlags, registry }: { item: CodexItem; open: boolean; onToggle: () => void; llmFlags: Flag[]; registry: RegistryRecord | null }) {
  const { t } = useLang()
  const law = t.codexLaw[item.key]
  const s = STATUS_ICON[item.status]
  return (
    <li className="rounded-2xl border border-slate-200 bg-white">
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        className="flex min-h-14 w-full items-center gap-3 px-4 py-3 text-left"
      >
        <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-full border-2 text-lg font-bold ${s.cls}`} aria-hidden>
          {s.sym}
        </span>
        <span className="flex-1">
          <span className="block font-medium text-slate-900">{t.codex[item.key]}</span>
          <span className="block text-sm text-slate-600">{t.result.status[item.status]}</span>
        </span>
        <svg viewBox="0 0 24 24" className={`h-5 w-5 shrink-0 text-slate-500 transition ${open ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" strokeWidth={2} aria-hidden>
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>
      {open && (
        <div className="space-y-3 border-t border-slate-100 px-4 py-4">
          {item.note && <p className="text-sm text-slate-700">{t.codexNotes[item.note]}</p>}
          {item.evidence.length > 0
            ? item.evidence.map((ev, i) => (
                <EvidenceDetail key={i} ev={ev} showFlag={!item.derived} aiFound={ev.type === 'text' && llmFlags.includes(ev.flag)} />
              ))
            : !item.note && <p className="text-sm text-slate-600">{t.result.noEvidence}</p>}
          <div className="space-y-1 rounded-xl bg-slate-50 px-3 py-2 text-xs text-slate-600">
            <p>
              ⚖{' '}
              {law ? (
                <a href={LAW_URL} target="_blank" rel="noreferrer" className="text-brand underline underline-offset-2">
                  {t.result.law}, {law}
                </a>
              ) : (
                t.result.lawNone
              )}
            </p>
            {registry?.source_ref && (
              <p>
                🗂 {t.result.registrySource}: <SourceRef value={registry.source_ref} />
                {registry.valid_from ? ` · ${registry.valid_from}` : ''}
              </p>
            )}
          </div>
        </div>
      )}
    </li>
  )
}

function Questions({ questions }: { questions: string[] }) {
  const { t } = useLang()
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    const text = questions.map((q, i) => `${i + 1}. ${q}`).join('\n')
    try {
      await navigator.clipboard.writeText(text)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      /* clipboard недоступен */
    }
  }
  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white shadow-sm p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="text-xl font-semibold">{t.result.questionsTitle}</h3>
        <button
          type="button"
          onClick={copy}
          className="min-h-11 rounded-xl border border-brand px-4 font-semibold text-brand hover:bg-brand-soft"
        >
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

export function ResultView({ result }: { result: CheckResult }) {
  const { t, lang } = useLang()
  const { listing, prediction, registry } = result
  const codex = useMemo(() => buildCodex(result), [result])
  const [openKey, setOpenKey] = useState<string | null>(null)
  const [evidenceMode, setEvidenceMode] = useState(false)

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
      <RiskCard risk={prediction.risk} />

      {result.llmCalled && (
        <p className="flex flex-wrap items-center gap-2 rounded-2xl border border-violet-200 bg-violet-50 px-5 py-3 text-violet-900">
          <span className="rounded-full bg-violet-600 px-3 py-0.5 text-sm font-semibold text-white">✦ {t.result.aiUsed}</span>
          <span>
            {result.llmFlags.length
              ? `${t.result.aiAdded}: ${result.llmFlags.map((f) => t.flags[f]).join(', ')}`
              : t.result.aiNone}
          </span>
        </p>
      )}

      <section className="grid gap-3 rounded-2xl border border-slate-200/80 bg-white shadow-sm p-6 sm:grid-cols-3">
        <div className="sm:col-span-2">
          <p className="text-sm text-slate-600">{t.result.object}</p>
          <p className="text-lg font-semibold">{registry?.name ?? t.result.objectUnknown}</p>
          {registry && (
            <p className="text-sm text-slate-600">{[registry.developer, prediction.complex_id].filter(Boolean).join(' · ')}</p>
          )}
          {registry?.synthetic && (
            <span className="mt-1 inline-block rounded-full border border-dashed border-slate-400 px-2 py-0.5 text-xs text-slate-600">
              {t.result.syntheticRecord}
            </span>
          )}
        </div>
        <div>
          <p className="text-sm text-slate-600">{t.result.date}</p>
          <p className="text-lg font-semibold">{listing.date}</p>
          <p className="mt-1 text-xs text-slate-500">
            {t.result.confidence}: {Math.round(prediction.match_confidence * 100)}%
          </p>
        </div>
      </section>

      {showMissing && (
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

      <section>
        <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
          <div>
            <h3 className="text-xl font-semibold">{t.result.codexTitle}</h3>
            <p className="text-sm text-slate-600">{t.result.codexHint}</p>
          </div>
          <button
            type="button"
            onClick={() => setEvidenceMode((v) => !v)}
            aria-pressed={evidenceMode}
            className={`min-h-11 rounded-xl px-4 font-semibold ${evidenceMode ? 'bg-brand text-white' : 'border border-brand text-brand hover:bg-brand-soft'}`}
          >
            {t.result.evidenceMode}
          </button>
        </div>

        <div className={evidenceMode ? 'grid gap-6 lg:grid-cols-2' : ''}>
          <div className="space-y-3">
          <div className="rounded-2xl border border-slate-200/80 bg-white shadow-sm p-4 text-sm">
            <p className="mb-2 font-semibold text-slate-800">{t.result.legendTitle}</p>
            <ul className="grid gap-1.5 sm:grid-cols-2">
              {(['ok', 'fail', 'unknown', 'na'] as CodexStatus[]).map((st) => (
                <li key={st} className="flex items-start gap-2 text-slate-700">
                  <span className={`grid h-6 w-6 shrink-0 place-items-center rounded-full border-2 text-xs font-bold ${STATUS_ICON[st].cls}`} aria-hidden>
                    {STATUS_ICON[st].sym}
                  </span>
                  {t.result.legend[st]}
                </li>
              ))}
            </ul>
          </div>
          <ul className="space-y-2">
            {codex.map((item) => (
              <CodexRow
                key={item.key}
                item={item}
                open={openKey === item.key}
                onToggle={() => setOpenKey(openKey === item.key ? null : item.key)}
                llmFlags={result.llmFlags}
                registry={registry}
              />
            ))}
          </ul>
          </div>

          {evidenceMode && (
            <aside className="space-y-4 lg:sticky lg:top-24 lg:self-start">
              <div className="rounded-2xl border border-slate-200/80 bg-white shadow-sm p-6">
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

      <section className="rounded-2xl border border-slate-200/80 bg-white shadow-sm p-6">
        <h3 className="text-xl font-semibold">{t.result.adviceTitle}</h3>
        {lang === 'en' && (
          <p className="mt-2 inline-block rounded-lg bg-amber-100 px-2 py-1 text-sm font-medium text-amber-900">{t.result.enAdviceNote}</p>
        )}
        <p className="mt-3 text-lg text-slate-800" lang={lang === 'kk' ? 'kk' : 'ru'}>
          {summary}
        </p>
      </section>

      {questions.length > 0 && (
        <div lang={lang === 'kk' ? 'kk' : 'ru'}>
          <Questions questions={questions} />
        </div>
      )}
    </div>
  )
}
