// Специалист: «Заявки на добавление ЖК» → «Добавить в реестр» (название, застройщик, адрес, source_ref, дата; статусы unknown).
import { useCallback, useEffect, useState } from 'react'
import { addRequestToRegistry, getRequests, type ComplexRequest } from '../api'
import { useLang } from '../lang'
import { fmtDate } from './CodexParts'

function AddForm({ req, onDone }: { req: ComplexRequest; onDone: () => void }) {
  const { t } = useLang()
  const [name, setName] = useState(req.name)
  const [developer, setDeveloper] = useState(req.developer)
  const [address, setAddress] = useState(req.address)
  const [url, setUrl] = useState('')
  const [accessed, setAccessed] = useState(new Date().toISOString().slice(0, 10))
  const [err, setErr] = useState('')
  const field = 'mt-1 min-h-10 w-full rounded-lg border border-slate-300 bg-stone-50 px-3 text-sm focus:border-brand focus:outline-none'
  const save = async () => {
    setErr('')
    try {
      await addRequestToRegistry(req.id, { name, developer, address, source_url: url.trim(), accessed })
      onDone()
    } catch (e) {
      setErr(`${t.reqs.error}: ${e instanceof Error ? e.message : String(e)}`)
    }
  }
  return (
    <form
      className="mt-3 space-y-2 rounded-xl bg-slate-50 p-3"
      onSubmit={(e) => {
        e.preventDefault()
        void save()
      }}
    >
      <p className="text-xs text-slate-600">{t.reqs.note}</p>
      <div className="grid gap-2 sm:grid-cols-2">
        <label className="text-xs text-slate-700">
          {t.req.name} *
          <input value={name} onChange={(e) => setName(e.target.value)} required minLength={2} className={field} />
        </label>
        <label className="text-xs text-slate-700">
          {t.reg.developer}
          <input value={developer} onChange={(e) => setDeveloper(e.target.value)} className={field} />
        </label>
        <label className="text-xs text-slate-700">
          {t.devchat.card.address}
          <input value={address} onChange={(e) => setAddress(e.target.value)} className={field} />
        </label>
        <label className="text-xs text-slate-700">
          {t.reqs.date} *
          <input type="date" value={accessed} onChange={(e) => setAccessed(e.target.value)} required className={field} />
        </label>
        <label className="text-xs text-slate-700 sm:col-span-2">
          {t.reqs.source} *
          <input type="url" value={url} onChange={(e) => setUrl(e.target.value)} required placeholder="https://…" className={field} />
        </label>
      </div>
      {err && <p className="text-sm text-risk-red">{err}</p>}
      <button type="submit" className="min-h-10 rounded-lg bg-navy px-4 text-sm font-semibold text-white">
        {t.reqs.save}
      </button>
    </form>
  )
}

export function RequestsPanel() {
  const { t } = useLang()
  const [rows, setRows] = useState<ComplexRequest[] | null>(null)
  const [open, setOpen] = useState<string | null>(null)
  const load = useCallback(() => {
    getRequests()
      .then(setRows)
      .catch(() => setRows(null))
  }, [])
  useEffect(load, [load])
  if (!rows) return null
  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
      <h2 className="text-xl font-semibold">
        {t.reqs.title} <span className="text-slate-500">({rows.length})</span>
      </h2>
      {!rows.length && <p className="mt-2 text-sm text-slate-500">{t.reqs.empty}</p>}
      <ul className="mt-3 max-h-[28rem] space-y-2 overflow-y-auto">
        {rows.map((r) => (
          <li key={r.id} className="rounded-xl border border-slate-200 p-3 text-sm">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold">{r.name}</span>
              {r.address && <span className="text-slate-600">· {r.address}</span>}
              {r.developer && <span className="text-slate-600">· {r.developer}</span>}
              <span className="text-xs text-slate-500">{fmtDate(r.ts.slice(0, 10))}</span>
              <span className={`ml-auto rounded-full px-2 py-0.5 text-xs font-semibold ${r.status === 'added' ? 'bg-risk-green-bg text-risk-green' : 'bg-amber-100 text-amber-900'}`}>
                {r.status === 'added' ? `${t.reqs.statusAdded}: ${r.complex_id}` : t.reqs.statusNew}
              </span>
            </div>
            {r.comment && <p className="mt-1 text-slate-600">{r.comment}</p>}
            {r.status === 'new' &&
              (open === r.id ? (
                <AddForm
                  req={r}
                  onDone={() => {
                    setOpen(null)
                    load()
                  }}
                />
              ) : (
                <button type="button" onClick={() => setOpen(r.id)} className="mt-2 min-h-10 rounded-lg border border-brand px-3 text-sm font-semibold text-brand">
                  {t.reqs.add}
                </button>
              ))}
          </li>
        ))}
      </ul>
    </section>
  )
}
