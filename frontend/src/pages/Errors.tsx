import { useEffect, useState } from 'react'
import { getMetrics } from '../api'
import { CountUp, FillBar, Reveal } from '../components/anim'
import { DemoBadge } from '../components/Layout'
import { RiskChip } from '../components/risk'
import { useLang } from '../lang'
import type { HardCaseBlock, MetricsView } from '../types'

const pct = (v: number | null | undefined) => (v === null || v === undefined ? '—' : `${Math.round(v * 100)}%`)

function Badge({ children }: { children: string }) {
  return (
    <span className="inline-flex items-center rounded-full border border-dashed border-slate-400 bg-white px-3 py-1 text-xs font-semibold uppercase tracking-wide text-slate-600">
      {children}
    </span>
  )
}

function Card({ children, className = '' }: { children: React.ReactNode; className?: string }) {
  return <section className={`rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm sm:p-6 ${className}`}>{children}</section>
}

export function Errors() {
  const { t } = useLang()
  const [data, setData] = useState<MetricsView | null>(null)

  useEffect(() => {
    void getMetrics().then(setData)
  }, [])

  const live = data?.source === 'api'
  const liveLabel = live ? t.errors.liveBadge.replace('{n}', String(data?.n ?? '')).replace('{kk}', String(data?.nKk ?? '')) : ''
  const metrics = data?.metrics ?? []
  const errors = data?.errors ?? []
  const verdictCls = { ok: 'text-risk-green', error: 'text-risk-red', disputed: 'text-risk-yellow' } as const

  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <h1 className="text-3xl font-bold">{t.errors.title}</h1>
        <p className="max-w-2xl text-lg text-slate-700">{t.errors.intro}</p>
      </section>

      <Reveal>
        <section className="rounded-2xl border border-navy/10 bg-brand-soft/60 p-5">
          <h2 className="font-semibold text-navy">{t.errs.purposeTitle}</h2>
          <p className="mt-1 text-slate-800">{t.errs.purpose}</p>
        </section>
      </Reveal>

      {/* --- главное: реальные объявления */}
      {data?.real && (
        <Reveal>
        <Card>
          <h2 className="text-xl font-semibold text-navy">{t.errs.realHeadline}</h2>
          <div className="mt-4 grid gap-4 sm:grid-cols-3">
            {([
              ['ok', data.real.ok, 'text-risk-green', 'bg-risk-green'],
              ['errors', data.real.errors, 'text-risk-red', 'bg-risk-red'],
              ['disputed', data.real.disputed, 'text-risk-yellow', 'bg-risk-yellow-accent'],
            ] as const).map(([k, v, txt, bar]) => (
              <div key={k} className="rounded-2xl border border-slate-200 bg-slate-50/60 p-4">
                <p className={`text-5xl font-bold ${txt}`}>
                  <CountUp value={v} />
                </p>
                <p className="mt-1 font-medium text-slate-800">
                  {t.errs[k]} <span className="text-slate-500">{t.errs.of.replace('{n}', String(data.real!.n))}</span>
                </p>
                <div className="mt-3">
                  <FillBar value={v / data.real!.n} cls={bar} label={t.errs[k]} text={`${v}/${data.real!.n}`} />
                </div>
              </div>
            ))}
          </div>
          <p className="mt-4 text-sm text-slate-600">{t.errs.realNote}</p>
          <details className="mt-4">
            <summary className="min-h-11 cursor-pointer py-2 font-medium text-brand">{t.errors.realTitle}</summary>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead className="text-slate-500">
                <tr>
                  {(['id', 'complex', 'match', 'risk', 'flags', 'verdict', 'comment'] as const).map((k) => (
                    <th key={k} className="px-2 py-2 font-semibold">{t.errors.realCols[k]}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.real.rows.map((r) => (
                  <tr key={r.listing_id} className="border-t border-slate-100 align-top">
                    <td className="whitespace-nowrap px-2 py-2 font-mono text-xs">{r.listing_id}</td>
                    <td className="px-2 py-2">{r.complex_text ?? '—'}</td>
                    <td className="px-2 py-2 text-xs">{r.match_status}{r.complex_id ? ` · ${r.complex_id}` : ''}</td>
                    <td className="px-2 py-2"><RiskChip risk={r.risk} /></td>
                    <td className="px-2 py-2 text-xs">{r.flags.length ? r.flags.map((f) => t.flags[f]).join(', ') : '—'}</td>
                    <td className={`px-2 py-2 font-semibold ${r.verdict ? verdictCls[r.verdict] : ''}`}>
                      {r.verdict ? t.errors.verdict[r.verdict] : '—'}
                    </td>
                    <td className="px-2 py-2 text-xs text-slate-600">{r.comment}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          </details>
        </Card>
        </Reveal>
      )}

      {/* --- синтетика */}
      <Reveal>
      <Card>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl font-semibold">{t.errors.synthTitle}</h2>
          <div className="flex flex-wrap gap-2">
            <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-900">{t.errs.synthBadge}</span>
            {data && (live ? <Badge>{liveLabel}</Badge> : <DemoBadge />)}
          </div>
        </div>
        {data && (
          <p className="mb-5 rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-900">
            {live ? t.errs.synthNote : t.errors.demoNote}
          </p>
        )}
        <div className="mb-5 flex flex-wrap gap-4 text-sm">
          <span className="flex items-center gap-2"><span className="h-4 w-4 rounded bg-brand" aria-hidden />{t.errors.ours}</span>
          <span className="flex items-center gap-2"><span className="h-4 w-4 rounded bg-slate-300" aria-hidden />{t.errors.baseline}</span>
        </div>
        <ul className="grid gap-5 md:grid-cols-2">
          {metrics.map((m) => (
            <li key={m.key}>
              <p className="mb-1.5 font-medium">{t.errors.metrics[m.key]}</p>
              <div className="space-y-1.5">
                <Bar value={m.ours} cls="bg-brand" label={t.errors.ours} />
                <Bar value={m.baseline} cls="bg-slate-300" label={t.errors.baseline} />
              </div>
            </li>
          ))}
        </ul>
      </Card>
      </Reveal>

      {/* --- прирост от ИИ */}
      {data?.hard && (
        <Card>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-semibold">✦ {t.errors.llmTitle}</h2>
            <Badge>{t.errors.llmNote}</Badge>
          </div>
          <div className="mb-4 flex flex-wrap gap-4 text-sm">
            <span className="flex items-center gap-2"><span className="h-4 w-4 rounded bg-slate-300" aria-hidden />{t.errors.rulesOnly}</span>
            <span className="flex items-center gap-2"><span className="h-4 w-4 rounded bg-violet-600" aria-hidden />{t.errors.rulesLlm}</span>
          </div>
          <ul className="grid gap-5 md:grid-cols-3">
            {(['risk_accuracy', 'recall_red', 'macro_f1_flags'] as (keyof HardCaseBlock)[]).map((k) => (
              <li key={k}>
                <p className="mb-1.5 font-medium">{t.errors.hardMetrics[k]}</p>
                <div className="space-y-1.5">
                  <Bar value={data.hard!.rules[k] ?? 0} cls="bg-slate-300" label={t.errors.rulesOnly} />
                  <Bar value={data.hard!.llm[k] ?? 0} cls="bg-violet-600" label={t.errors.rulesLlm} />
                </div>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {/* --- известные ошибки */}
      <section>
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <h2 className="text-xl font-semibold">{t.errors.examplesTitle}</h2>
          <Badge>{t.errors.manualBadge}</Badge>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {errors.map((e, i) => (
            <article key={i} className="space-y-3 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
              <blockquote className="border-l-4 border-amber-400 pl-3 text-slate-900">«{e.listing_text}»</blockquote>
              <dl className="grid grid-cols-2 gap-2 text-sm">
                <div>
                  <dt className="text-slate-600">{t.errors.expected}</dt>
                  <dd className="break-all font-mono font-semibold text-risk-green">{e.expected}</dd>
                </div>
                <div>
                  <dt className="text-slate-600">{t.errors.got}</dt>
                  <dd className="break-all font-mono font-semibold text-risk-red">{e.got}</dd>
                </div>
              </dl>
              <p className="text-sm text-slate-700">{t.errors.reasons[e.reason_key]}</p>
            </article>
          ))}
        </div>
      </section>
    </div>
  )
}

function Bar({ value, cls, label }: { value: number; cls: string; label: string }) {
  return <FillBar value={value} cls={cls} label={label} text={pct(value)} />
}
