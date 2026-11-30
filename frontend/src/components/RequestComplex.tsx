// «Запросить добавление ЖК»: заявка без персональных данных → data/requests.jsonl.
// «ЖК не найден»: экран вместо тупика «Недостаточно данных» (статус не угадываем).
import { useEffect, useState } from 'react'
import { getRegistry, requestComplex } from '../api'
import { useLang } from '../lang'
import type { CheckResult } from '../types'
import { SourceRef } from './Evidence'

export function RequestComplexForm({ initial, onClose }: { initial?: { name?: string; address?: string }; onClose?: () => void }) {
  const { t } = useLang()
  const [name, setName] = useState(initial?.name ?? '')
  const [address, setAddress] = useState(initial?.address ?? '')
  const [developer, setDeveloper] = useState('')
  const [comment, setComment] = useState('')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null)
  const field = 'mt-1 min-h-11 w-full rounded-xl border border-slate-300 bg-stone-50 px-3 text-base focus:border-brand focus:outline-none'

  const send = async () => {
    if (name.trim().length < 2) return
    setBusy(true)
    setMsg(null)
    try {
      await requestComplex({ name, address, developer, comment })
      setMsg({ ok: true, text: t.req.sent })
    } catch (e) {
      setMsg({ ok: false, text: `${t.req.error}: ${e instanceof Error ? e.message : String(e)}` })
    } finally {
      setBusy(false)
    }
  }

  if (msg?.ok) return <p className="rounded-xl bg-risk-green-bg px-4 py-3 font-medium text-risk-green">✓ {msg.text}</p>

  return (
    <form
      className="space-y-3"
      onSubmit={(e) => {
        e.preventDefault()
        void send()
      }}
    >
      <p className="rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900">{t.req.privacy}</p>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="text-sm text-slate-700">
          {t.req.name} *
          <input value={name} onChange={(e) => setName(e.target.value)} required minLength={2} maxLength={200} className={field} />
        </label>
        <label className="text-sm text-slate-700">
          {t.req.address}
          <input value={address} onChange={(e) => setAddress(e.target.value)} maxLength={300} className={field} />
        </label>
        <label className="text-sm text-slate-700">
          {t.req.developer}
          <input value={developer} onChange={(e) => setDeveloper(e.target.value)} maxLength={200} className={field} />
        </label>
        <label className="text-sm text-slate-700">
          {t.req.comment}
          <input value={comment} onChange={(e) => setComment(e.target.value)} maxLength={500} className={field} />
        </label>
      </div>
      {msg && !msg.ok && <p className="text-sm text-risk-red">{msg.text}</p>}
      <div className="flex flex-wrap gap-2">
        <button type="submit" disabled={busy || name.trim().length < 2} className="min-h-11 rounded-xl bg-navy px-5 font-semibold text-white disabled:opacity-50">
          {t.req.send}
        </button>
        {onClose && (
          <button type="button" onClick={onClose} className="min-h-11 rounded-xl border border-slate-300 px-4 text-slate-700">
            {t.req.cancel}
          </button>
        )}
      </div>
    </form>
  )
}

/** Уникальные ссылки-источники реального (не синтетического) реестра. */
function useRegistrySources(): string[] {
  const [urls, setUrls] = useState<string[]>([])
  useEffect(() => {
    getRegistry()
      .then(({ items }) => {
        const seen = new Set<string>()
        for (const i of items) {
          if (i.synthetic || !i.source_ref) continue
          const u = /https?:\/\/\S+/.exec(i.source_ref)?.[0]
          if (u) seen.add(u)
        }
        setUrls([...seen].slice(0, 6))
      })
      .catch(() => setUrls([]))
  }, [])
  return urls
}

export function NotFoundPanel({ result }: { result: CheckResult }) {
  const { t } = useLang()
  const sources = useRegistrySources()
  const [showForm, setShowForm] = useState(false)
  const lookup = result.prediction.evidence.find((e) => e.type === 'lookup')
  const initial = {
    name: lookup?.type === 'lookup' ? (lookup.keys.name ?? lookup.keys.complex_name ?? '') : '',
    address: result.listing.address_raw ?? (lookup?.type === 'lookup' ? (lookup.keys.address ?? '') : ''),
  }
  const step = (n: number, title: string, body: React.ReactNode) => (
    <li className="flex gap-3">
      <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-navy font-bold text-white" aria-hidden>
        {n}
      </span>
      <div className="min-w-0 flex-1">
        <p className="font-semibold text-slate-900">{title}</p>
        <div className="mt-1 text-slate-700">{body}</div>
      </div>
    </li>
  )
  return (
    <section data-guide="not-found" className="rounded-2xl border-2 border-dashed border-risk-gray bg-white p-5 sm:p-6">
      <h3 className="text-xl font-bold text-navy">{t.notFound.title}</h3>
      <p className="mt-1 text-slate-700">{t.notFound.intro}</p>
      <ol className="mt-4 space-y-4">
        {step(
          1,
          t.notFound.step1Title,
          <>
            <p>{t.notFound.step1}</p>
            {result.missing.length > 0 && (
              <ul className="mt-1 list-disc pl-5 text-sm">
                {result.missing.map((m) => (
                  <li key={m}>{t.missing[m]}</li>
                ))}
              </ul>
            )}
          </>,
        )}
        {step(
          2,
          t.notFound.step2Title,
          <>
            <p>{t.notFound.step2}</p>
            {sources.length ? (
              <ul className="mt-1 space-y-1 text-sm">
                {sources.map((u) => (
                  <li key={u} className="break-all">
                    <SourceRef value={u} />
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500">{t.notFound.none}</p>
            )}
          </>,
        )}
        {step(
          3,
          t.notFound.step3Title,
          <>
            <p>{t.notFound.step3}</p>
            {showForm ? (
              <div className="mt-3">
                <RequestComplexForm initial={initial} onClose={() => setShowForm(false)} />
              </div>
            ) : (
              <button type="button" onClick={() => setShowForm(true)} className="mt-2 min-h-11 rounded-xl bg-amber-500 px-4 font-semibold text-navy hover:bg-amber-400">
                {t.req.button}
              </button>
            )}
          </>,
        )}
      </ol>
    </section>
  )
}
