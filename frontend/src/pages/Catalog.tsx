// Каталог ЖК: карточки реестра (без учебных синтетических), ссылки застройщика — только из data/developer_links.csv.
import { Building2, ExternalLink, PlayCircle } from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import { getCatalog, type CatalogItem } from '../api'
import { fmtDate } from '../components/CodexParts'
import { SourceRef } from '../components/Evidence'
import { RequestComplexForm } from '../components/RequestComplex'
import { useLang } from '../lang'

export function Catalog() {
  const { t } = useLang()
  const [items, setItems] = useState<CatalogItem[] | null>(null)
  const [err, setErr] = useState('')
  const [q, setQ] = useState('')
  const [showForm, setShowForm] = useState(false)

  useEffect(() => {
    getCatalog()
      .then((b) => setItems(b.items))
      .catch((e) => setErr(e instanceof Error ? e.message : String(e)))
  }, [])

  const shown = useMemo(() => {
    const ql = q.trim().toLowerCase()
    return (items ?? []).filter((i) => !ql || [i.name, i.developer, i.address].some((v) => (v ?? '').toLowerCase().includes(ql)))
  }, [items, q])

  return (
    <div className="space-y-6">
      <section className="space-y-3">
        <h1 className="text-3xl font-bold text-navy">{t.catalog.title}</h1>
        {items && (
          <p className="max-w-3xl text-lg text-slate-700">
            {t.catalog.intro.replace('{n}', String(items.length))}{' '}
            <button type="button" onClick={() => setShowForm((v) => !v)} className="font-semibold text-brand underline underline-offset-2">
              {t.req.button}
            </button>
          </p>
        )}
        {showForm && (
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <RequestComplexForm onClose={() => setShowForm(false)} />
          </div>
        )}
      </section>

      {err && <p className="text-risk-red">{t.catalog.loadError}: {err}</p>}

      {items && (
        <input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder={t.catalog.search}
          aria-label={t.catalog.search}
          className="min-h-12 w-full rounded-xl border border-slate-300 bg-white px-4 text-base focus:border-brand focus:outline-none"
        />
      )}

      {items && !shown.length && <p className="text-slate-500">{t.catalog.empty}</p>}

      <ul className="grid gap-4 md:grid-cols-2">
        {shown.map((c) => (
          <li key={c.complex_id} className="flex flex-col rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
            <div className="flex items-start gap-3">
              <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-navy text-white" aria-hidden>
                <Building2 className="h-5 w-5" />
              </span>
              <div className="min-w-0">
                <h2 className="text-lg font-semibold text-slate-900">{c.name}</h2>
                <p className="font-mono text-xs text-slate-500">
                  {c.complex_id}
                  {c.added_by_request ? ` · ${t.catalog.addedByRequest}` : ''}
                </p>
              </div>
            </div>
            <dl className="mt-3 space-y-1 text-sm">
              <div className="flex flex-wrap gap-x-2">
                <dt className="text-slate-500">{t.reg.developer}:</dt>
                <dd className="font-medium">{c.developer ?? t.reg.developerNone}</dd>
              </div>
              <div className="flex flex-wrap gap-x-2">
                <dt className="text-slate-500">{t.devchat.card.address}:</dt>
                <dd className="font-medium">{c.address ?? t.catalog.noData}</dd>
              </div>
              <div className="flex flex-wrap gap-x-2">
                <dt className="text-slate-500">{t.reg.stage}:</dt>
                <dd className="font-medium">{t.reg.stageLabel[c.construction_status]}</dd>
              </div>
              <div className="flex flex-wrap gap-x-2">
                <dt className="text-slate-500">{t.reg.basis}:</dt>
                <dd className="font-medium">
                  {t.reg.basisLabel[c.basis_status]}
                  {c.valid_from ? ` (${t.catalog.since.replace('{date}', fmtDate(c.valid_from))})` : ''}
                </dd>
              </div>
              {c.source_ref && (
                <div className="flex flex-wrap gap-x-2">
                  <dt className="text-slate-500">{t.reg.source}:</dt>
                  <dd className="min-w-0 break-all text-xs">
                    <SourceRef value={c.source_ref} />
                  </dd>
                </div>
              )}
              <div className="pt-1 font-medium text-slate-700">{t.catalog.listings.replace('{n}', String(c.listings))}</div>
            </dl>
            <div className="mt-3 border-t border-slate-100 pt-3">
              <p className="text-sm font-semibold text-slate-800">{t.catalog.linksTitle}</p>
              {c.links.length ? (
                <ul className="mt-1 space-y-1 text-sm">
                  {c.links.map((l) => (
                    <li key={l.url} className="flex flex-wrap items-center gap-1.5">
                      {l.type === 'video' ? <PlayCircle className="h-4 w-4 text-slate-500" aria-hidden /> : <ExternalLink className="h-4 w-4 text-slate-500" aria-hidden />}
                      <a href={l.url} target="_blank" rel="noreferrer" className="break-all text-brand underline underline-offset-2">
                        {t.catalog.linkTypes[l.type] ?? l.type}
                      </a>
                      {l.source && <span className="text-xs text-slate-500">· {l.source}</span>}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-1 text-sm text-slate-500">{t.catalog.noData}</p>
              )}
            </div>
          </li>
        ))}
      </ul>
    </div>
  )
}
