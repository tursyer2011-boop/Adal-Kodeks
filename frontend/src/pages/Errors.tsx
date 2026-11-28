import { useEffect, useState } from 'react'
import { getMetrics } from '../api'
import { DemoBadge } from '../components/Layout'
import { useLang } from '../lang'
import type { ErrorExample, MetricPair } from '../types'

const pct = (v: number) => `${Math.round(v * 100)}%`

export function Errors() {
  const { t } = useLang()
  const [metrics, setMetrics] = useState<MetricPair[]>([])
  const [errors, setErrors] = useState<ErrorExample[]>([])

  useEffect(() => {
    void getMetrics().then((d) => {
      setMetrics(d.metrics)
      setErrors(d.errors)
    })
  }, [])

  return (
    <div className="space-y-8">
      <section className="space-y-2">
        <DemoBadge />
        <h1 className="text-3xl font-bold">{t.errors.title}</h1>
        <p className="max-w-2xl text-lg text-slate-700">{t.errors.intro}</p>
      </section>

      <section>
        <h2 className="mb-3 text-xl font-semibold">{t.errors.metricsTitle}</h2>
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
          {metrics.map((m) => (
            <div key={m.key} className="relative rounded-3xl border border-slate-200 bg-white p-5">
              <p className="text-sm text-slate-600">{t.errors.metrics[m.key]}</p>
              <p className="mt-2 text-3xl font-bold text-brand">{pct(m.ours)}</p>
              <p className="mt-1 text-xs font-semibold uppercase text-slate-500">{t.demoBadge}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-3xl border border-slate-200 bg-white p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-xl font-semibold">{t.errors.compareTitle}</h2>
          <DemoBadge />
        </div>
        <div className="mb-5 flex flex-wrap gap-4 text-sm">
          <span className="flex items-center gap-2"><span className="h-4 w-4 rounded bg-brand" aria-hidden />{t.errors.ours}</span>
          <span className="flex items-center gap-2"><span className="h-4 w-4 rounded bg-slate-300" aria-hidden />{t.errors.baseline}</span>
        </div>
        <ul className="space-y-5">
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
      </section>

      <section>
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <h2 className="text-xl font-semibold">{t.errors.examplesTitle}</h2>
          <DemoBadge />
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          {errors.map((e, i) => (
            <article key={i} className="space-y-3 rounded-3xl border border-slate-200 bg-white p-5">
              <blockquote className="border-l-4 border-amber-400 pl-3 text-slate-900">«{e.listing_text}»</blockquote>
              <dl className="grid grid-cols-2 gap-2 text-sm">
                <div>
                  <dt className="text-slate-600">{t.errors.expected}</dt>
                  <dd className="font-mono font-semibold text-risk-green">{e.expected}</dd>
                </div>
                <div>
                  <dt className="text-slate-600">{t.errors.got}</dt>
                  <dd className="font-mono font-semibold text-risk-red">{e.got}</dd>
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
  return (
    <div className="flex items-center gap-3">
      <div className="h-7 flex-1 overflow-hidden rounded-lg bg-slate-100" role="img" aria-label={`${label}: ${pct(value)}`}>
        <div className={`h-full rounded-lg ${cls}`} style={{ width: `${value * 100}%` }} />
      </div>
      <span className="w-12 text-right text-sm font-semibold tabular-nums">{pct(value)}</span>
    </div>
  )
}
