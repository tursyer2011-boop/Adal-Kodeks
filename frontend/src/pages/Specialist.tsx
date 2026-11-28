import { Fragment, useEffect, useMemo, useState } from 'react'
import { getSpecialistRows } from '../api'
import { DemoBadge } from '../components/Layout'
import { RISK_ORDER, RiskChip } from '../components/risk'
import { useLang } from '../lang'
import type { SpecialistRow } from '../types'

const firstQuote = (r: SpecialistRow) => {
  const ev = r.prediction.evidence.find((e) => e.type === 'text')
  return ev && ev.type === 'text' ? ev.quote : ''
}

export function Specialist() {
  const { t } = useLang()
  const [rows, setRows] = useState<SpecialistRow[]>([])
  const [query, setQuery] = useState('')
  const [desc, setDesc] = useState(true)
  const [group, setGroup] = useState(false)

  useEffect(() => {
    void getSpecialistRows().then(setRows)
  }, [])

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase()
    const filtered = q
      ? rows.filter((r) =>
          [r.complexName, r.developer, r.listing.text, r.listing.address_raw]
            .filter(Boolean)
            .some((s) => s!.toLowerCase().includes(q)),
        )
      : rows
    const rank = (r: SpecialistRow) => RISK_ORDER.indexOf(r.prediction.risk)
    return [...filtered].sort((a, b) => (desc ? rank(a) - rank(b) : rank(b) - rank(a)) || b.listing.date.localeCompare(a.listing.date))
  }, [rows, query, desc])

  const groups = useMemo(() => {
    if (!group) return [{ name: null as string | null, rows: visible }]
    const map = new Map<string, SpecialistRow[]>()
    for (const r of visible) {
      const k = r.developer ?? t.specialist.noDeveloper
      map.set(k, [...(map.get(k) ?? []), r])
    }
    return [...map.entries()].map(([name, rows]) => ({ name, rows }))
  }, [visible, group, t])

  const exportExcel = async () => {
    const { utils, writeFile } = await import('xlsx')
    const c = t.specialist.cols
    const data = groups.flatMap((g) =>
      g.rows.map((r) => ({
        listing_id: r.listing.listing_id,
        [c.risk]: t.risk.labels[r.prediction.risk],
        risk: r.prediction.risk,
        [c.complex]: r.complexName ?? t.specialist.notMatched,
        complex_id: r.prediction.complex_id ?? '',
        [c.developer]: r.developer ?? '',
        [c.flags]: r.prediction.flags.join(', '),
        [c.quote]: firstQuote(r),
        [c.date]: r.listing.date,
        text: r.listing.text,
      })),
    )
    const ws = utils.json_to_sheet(data)
    const wb = utils.book_new()
    utils.book_append_sheet(wb, ws, 'listings')
    writeFile(wb, `adal-kodeks-review-${new Date().toISOString().slice(0, 10)}.xlsx`)
  }

  const c = t.specialist.cols

  return (
    <div className="space-y-6">
      <section className="space-y-2">
        <DemoBadge />
        <h1 className="text-3xl font-bold">{t.specialist.title}</h1>
        <p className="text-lg text-slate-700">{t.specialist.intro}</p>
      </section>

      <div className="flex flex-col gap-3 rounded-3xl border border-slate-200 bg-white p-4 lg:flex-row lg:items-center">
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={t.specialist.search}
          aria-label={t.specialist.search}
          className="min-h-12 flex-1 rounded-xl border border-slate-300 px-4 text-base focus:border-brand focus:outline-none"
        />
        <button
          type="button"
          onClick={() => setDesc((v) => !v)}
          className="min-h-12 rounded-xl border border-slate-300 px-4 font-medium hover:bg-slate-50"
        >
          {t.specialist.sortByRisk}: {desc ? t.specialist.sortHigh : t.specialist.sortLow} {desc ? '↓' : '↑'}
        </button>
        <label className="flex min-h-12 cursor-pointer items-center gap-3 rounded-xl border border-slate-300 px-4 font-medium">
          <input type="checkbox" checked={group} onChange={(e) => setGroup(e.target.checked)} className="h-5 w-5 accent-brand" />
          {t.specialist.groupByDev}
        </label>
        <button type="button" onClick={exportExcel} className="min-h-12 rounded-xl bg-brand px-5 font-semibold text-white hover:bg-brand/90">
          ⬇ {t.specialist.download}
        </button>
      </div>

      <p className="text-sm text-slate-600">
        {visible.length} {t.specialist.rows}
      </p>

      {visible.length === 0 && <p className="rounded-2xl bg-white p-6 text-center text-slate-600">{t.specialist.empty}</p>}

      {/* Мобильная версия: карточки */}
      <div className="space-y-6 md:hidden">
        {groups.map((g) => (
          <div key={g.name ?? 'all'} className="space-y-3">
            {g.name && <h2 className="text-lg font-semibold text-brand">{g.name}</h2>}
            {g.rows.map((r) => (
              <article key={r.listing.listing_id} className="space-y-2 rounded-2xl border border-slate-200 bg-white p-4">
                <div className="flex items-center justify-between gap-2">
                  <RiskChip risk={r.prediction.risk} />
                  <span className="text-sm text-slate-600">{r.listing.date}</span>
                </div>
                <p className="font-semibold">{r.complexName ?? <span className="text-slate-500">{t.specialist.notMatched}</span>}</p>
                {!group && r.developer && <p className="text-sm text-slate-600">{r.developer}</p>}
                <FlagList flags={r.prediction.flags} />
                {firstQuote(r) && <p className="border-l-4 border-amber-400 pl-3 text-sm text-slate-800">«{firstQuote(r)}»</p>}
              </article>
            ))}
          </div>
        ))}
      </div>

      {/* Десктоп: таблица */}
      {visible.length > 0 && (
        <div className="hidden overflow-x-auto rounded-3xl border border-slate-200 bg-white md:block">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-600">
              <tr>
                <th className="px-4 py-3 font-semibold">{c.risk}</th>
                <th className="px-4 py-3 font-semibold">{c.complex}</th>
                <th className="px-4 py-3 font-semibold">{c.developer}</th>
                <th className="px-4 py-3 font-semibold">{c.flags}</th>
                <th className="px-4 py-3 font-semibold">{c.quote}</th>
                <th className="px-4 py-3 font-semibold">{c.date}</th>
              </tr>
            </thead>
            <tbody>
              {groups.map((g) => (
                <Fragment key={g.name ?? 'all'}>
                  {g.name && (
                    <tr className="bg-brand-soft">
                      <td colSpan={6} className="px-4 py-2 font-semibold text-brand">
                        {g.name} · {g.rows.length}
                      </td>
                    </tr>
                  )}
                  {g.rows.map((r) => (
                    <tr key={r.listing.listing_id} className="border-t border-slate-100 align-top">
                      <td className="px-4 py-3"><RiskChip risk={r.prediction.risk} /></td>
                      <td className="px-4 py-3 font-medium">{r.complexName ?? <span className="text-slate-500">{t.specialist.notMatched}</span>}</td>
                      <td className="px-4 py-3 text-slate-700">{r.developer ?? '—'}</td>
                      <td className="px-4 py-3"><FlagList flags={r.prediction.flags} /></td>
                      <td className="max-w-xs px-4 py-3 text-slate-800">{firstQuote(r) ? `«${firstQuote(r)}»` : '—'}</td>
                      <td className="whitespace-nowrap px-4 py-3 text-slate-600">{r.listing.date}</td>
                    </tr>
                  ))}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

function FlagList({ flags }: { flags: SpecialistRow['prediction']['flags'] }) {
  const { t } = useLang()
  if (flags.length === 0) return <span className="text-slate-400">—</span>
  return (
    <div className="flex flex-wrap gap-1.5">
      {flags.map((f) => (
        <span key={f} title={f} className="rounded-lg bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-800">
          {t.flags[f]}
        </span>
      ))}
    </div>
  )
}
