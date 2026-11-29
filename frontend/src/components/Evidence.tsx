import type { ReactNode } from 'react'
import { useLang } from '../lang'
import type { Evidence } from '../types'

const fmt = (n: number) => new Intl.NumberFormat('ru-RU').format(Math.round(n))

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-wrap justify-between gap-x-4 gap-y-0.5 border-b border-slate-100 py-1.5 last:border-0">
      <dt className="text-slate-600">{label}</dt>
      <dd className="break-all font-medium text-slate-900">{children}</dd>
    </div>
  )
}

export function EvidenceDetail({ ev, showFlag = true, aiFound = false }: { ev: Evidence; showFlag?: boolean; aiFound?: boolean }) {
  const { t } = useLang()
  return (
    <div className="rounded-2xl border border-slate-200/80 bg-white shadow-sm p-4">
      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
        {t.ev[ev.type]}
        {showFlag && (
          <>
            {' · '}
            <code className="normal-case">{ev.flag}</code>
          </>
        )}
      </p>
      {ev.type === 'text' && (
        <>
          <blockquote className="border-l-4 border-amber-400 pl-3 text-base text-slate-900">«{ev.quote}»</blockquote>
          {aiFound && (
            <p className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-violet-50 px-3 py-1 text-xs font-semibold text-violet-800">
              ✦ {t.result.aiFound}
            </p>
          )}
        </>
      )}
      {ev.type === 'registry' && (
        <dl className="text-sm">
          <Row label={t.ev.complex_id}>{ev.complex_id}</Row>
          <Row label={t.ev.source_ref}><SourceRef value={ev.source_ref} /></Row>
          {ev.date && <Row label={t.ev.date}>{ev.date}</Row>}
          <Row label={t.ev.field}>{ev.field}</Row>
          <Row label={t.ev.value}>{ev.value}</Row>
        </dl>
      )}
      {ev.type === 'lookup' && (
        <dl className="text-sm">
          {Object.entries(ev.keys).map(([k, v]) => (
            <Row key={k} label={`${t.ev.keys}: ${k}`}>
              {v}
            </Row>
          ))}
          {ev.registry_date && <Row label={t.ev.registryDate}>{ev.registry_date}</Row>}
          <Row label={t.ev.result}>{ev.match_status}</Row>
        </dl>
      )}
      {ev.type === 'calculation' && (
        <dl className="text-sm">
          <Row label={t.ev.price}>{fmt(ev.price_kzt)} ₸</Row>
          <Row label={t.ev.area}>{ev.area_m2} м²</Row>
          <Row label={t.ev.perM2}>{fmt(ev.price_kzt / ev.area_m2)} ₸</Row>
          <Row label={t.ev.median}>{fmt(ev.median_kzt_m2)} ₸</Row>
          <Row label={t.ev.threshold}>{fmt(ev.median_kzt_m2 * 0.75)} ₸</Row>
          <Row label={t.ev.district}>{ev.district_id}</Row>
          <Row label={t.ev.month}>{ev.month}</Row>
        </dl>
      )}
    </div>
  )
}

/** source_ref: ссылка кликабельна, дата обращения остаётся текстом. */
export function SourceRef({ value }: { value: string }) {
  const m = /(https?:\/\/\S+)(.*)/.exec(value)
  if (!m) return <>{value}</>
  return (
    <>
      <a href={m[1]} target="_blank" rel="noreferrer" className="text-brand underline underline-offset-2 break-all">
        {m[1]}
      </a>
      {m[2]}
    </>
  )
}

/** Текст объявления с подсветкой цитат. Цитата ищется как точная подстрока. */
export function HighlightedText({ text, quotes, active }: { text: string; quotes: string[]; active?: string | null }) {
  const ranges: { start: number; end: number; quote: string }[] = []
  for (const q of quotes) {
    if (!q) continue
    const start = text.indexOf(q)
    if (start >= 0) ranges.push({ start, end: start + q.length, quote: q })
  }
  ranges.sort((a, b) => a.start - b.start)

  const parts: ReactNode[] = []
  let pos = 0
  ranges.forEach((r, i) => {
    if (r.start < pos) return // перекрытие — пропускаем
    if (r.start > pos) parts.push(text.slice(pos, r.start))
    parts.push(
      <mark key={i} className={`quote ${active === r.quote ? 'quote-active' : ''}`}>
        {text.slice(r.start, r.end)}
      </mark>,
    )
    pos = r.end
  })
  parts.push(text.slice(pos))

  return <p className="whitespace-pre-wrap text-lg leading-relaxed text-slate-900">{parts}</p>
}
