// Специалист: «Последняя сверка», «Журнал обновлений» (с откатом), «Предложения», источники.
import { History, Lightbulb, RefreshCw, RotateCcw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { getRefreshStatus, rollbackRefresh, runRefresh, type RefreshStatus } from '../api'
import { useLang } from '../lang'
import { fmtDate } from './CodexParts'

const fmtTs = (ts: string | null | undefined) => (ts ? `${fmtDate(ts.slice(0, 10))} ${ts.slice(11, 16)}` : '—')

export function RefreshPanel() {
  const { t } = useLang()
  const r = t.refresh
  const [st, setSt] = useState<RefreshStatus | null>(null)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')
  const [tab, setTab] = useState<'log' | 'sugg' | 'sources'>('log')

  const load = useCallback(() => {
    getRefreshStatus()
      .then(setSt)
      .catch(() => setSt(null))
  }, [])
  useEffect(load, [load])

  if (!st) return null

  const run = async () => {
    setBusy(true)
    setMsg('')
    try {
      const s = await runRefresh()
      setMsg(r.ran.replace('{items}', String(s.items)).replace('{media}', String(s.media_added)).replace('{auto}', String(s.auto_updates)).replace('{sugg}', String(s.suggestions)))
      load()
    } catch (e) {
      setMsg(`${r.error}: ${e instanceof Error ? e.message : String(e)}`)
    } finally {
      setBusy(false)
    }
  }

  const rollback = async (id: string) => {
    try {
      await rollbackRefresh(id)
      load()
    } catch (e) {
      setMsg(`${r.error}: ${e instanceof Error ? e.message : String(e)}`)
    }
  }

  const typeLabel = (type: string) => (r.types as Record<string, string>)[type] ?? type

  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm text-slate-600">{r.lastRun}</p>
          <p className="text-lg font-semibold text-navy">{st.running ? r.running : fmtTs(st.last_run)}</p>
          {st.registry_date && <p className="text-sm text-slate-600">{t.cx.registryDate.replace('{date}', fmtDate(st.registry_date))}</p>}
        </div>
        <button
          type="button"
          onClick={() => void run()}
          disabled={busy || st.running}
          className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-brand px-4 font-semibold text-brand hover:bg-brand-soft disabled:opacity-50"
        >
          <RefreshCw className={`h-4 w-4 ${busy ? 'animate-spin' : ''}`} aria-hidden /> {busy ? r.running : r.runNow}
        </button>
      </div>
      <p className="mt-2 text-xs text-slate-500">{r.note}</p>
      {msg && <p className="mt-2 rounded-xl bg-slate-50 px-3 py-2 text-sm text-slate-700">{msg}</p>}

      <div className="mt-4 flex flex-wrap gap-2" role="tablist">
        {(
          [
            ['log', r.logTitle, History, st.log.length],
            ['sugg', r.suggTitle, Lightbulb, st.suggestions.length],
            ['sources', r.sourcesTitle, RefreshCw, st.sources.length],
          ] as const
        ).map(([k, label, Icon, n]) => (
          <button
            key={k}
            type="button"
            role="tab"
            aria-selected={tab === k}
            onClick={() => setTab(k)}
            className={`inline-flex min-h-10 items-center gap-2 rounded-xl px-3 text-sm font-semibold ${tab === k ? 'bg-navy text-white' : 'border border-slate-300 text-slate-700'}`}
          >
            <Icon className="h-4 w-4" aria-hidden /> {label} <span className="opacity-70">({n})</span>
          </button>
        ))}
      </div>

      <div className="mt-3 max-h-80 overflow-y-auto">
        {tab === 'log' &&
          (st.log.length ? (
            <ul className="space-y-2 text-sm">
              {st.log.map((e) => (
                <li key={e.id} className="rounded-xl border border-slate-200 p-3">
                  <p className="flex flex-wrap items-center gap-2">
                    <span className="text-slate-500">{fmtTs(e.ts)}</span>
                    <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-semibold">{typeLabel(e.type)}</span>
                    {e.complex_id && <span className="font-mono text-xs">{e.complex_id}</span>}
                    {e.type === 'auto_update' && (
                      <span className="font-medium">
                        {e.old} → {e.new} · {r.auto}
                      </span>
                    )}
                    {e.type === 'auto_update' &&
                      (e.rolled_back ? (
                        <span className="text-xs text-slate-500">{r.rolledBack}</span>
                      ) : (
                        <button
                          type="button"
                          onClick={() => void rollback(e.id)}
                          className="ml-auto inline-flex min-h-9 items-center gap-1 rounded-lg border border-risk-red px-2 text-xs font-semibold text-risk-red"
                        >
                          <RotateCcw className="h-3.5 w-3.5" aria-hidden /> {r.rollback}
                        </button>
                      ))}
                  </p>
                  {e.quote && <blockquote className="mt-1 border-l-4 border-slate-300 pl-2 text-slate-700">«{e.quote}»</blockquote>}
                  {e.url && (
                    <a href={e.url} target="_blank" rel="noreferrer" className="mt-1 block break-all text-xs text-brand underline">
                      {e.url}
                    </a>
                  )}
                  {e.reason && <p className="mt-1 text-xs text-slate-500">{e.reason}</p>}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-500">{r.empty}</p>
          ))}
        {tab === 'sugg' &&
          (st.suggestions.length ? (
            <ul className="space-y-2 text-sm">
              {st.suggestions.map((s) => (
                <li key={s.id} className="rounded-xl border border-amber-200 bg-amber-50/50 p-3">
                  <p className="flex flex-wrap gap-2">
                    <span className="text-slate-500">{fmtTs(s.ts)}</span>
                    <span className="font-mono text-xs">{s.complex_id}</span>
                    {s.candidate && <span className="font-medium">→ {s.candidate}?</span>}
                  </p>
                  <blockquote className="mt-1 border-l-4 border-amber-300 pl-2 text-slate-700">«{s.quote}»</blockquote>
                  <p className="mt-1 text-xs text-slate-600">{s.reason}</p>
                  <a href={s.url} target="_blank" rel="noreferrer" className="block break-all text-xs text-brand underline">
                    {s.url}
                  </a>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-500">{r.emptySugg}</p>
          ))}
        {tab === 'sources' && (
          <ul className="space-y-2 text-sm">
            {st.sources.map((s) => (
              <li key={s.source_id} className="rounded-xl border border-slate-200 p-3">
                <p className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold">{s.name}</span>
                  <span className="rounded-full bg-slate-100 px-2 text-xs">{s.type}</span>
                  <span className={`text-xs font-semibold ${s.status === 'ok' ? 'text-risk-green' : 'text-risk-red'}`}>{s.status === 'ok' ? r.ok : r.noAccess}</span>
                </p>
                {s.url && <p className="break-all text-xs text-slate-600">{s.url}</p>}
                <p className="text-xs text-slate-500">{s.note}</p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
