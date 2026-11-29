// Части Кодекса, общие для списка и книги: статус, запись реестра, доказательства, «что уточнить».
import type { ReactNode } from 'react'
import { mapLinks } from '../api'
import type { CodexItem, CodexStatus } from '../codex'
import { useLang } from '../lang'
import type { CheckResult, Claim, MediaMention, RegistryRecord } from '../types'
import { EvidenceDetail, SourceRef } from './Evidence'

export const STATUS_ICON: Record<CodexStatus, { sym: string; cls: string }> = {
  ok: { sym: '✓', cls: 'bg-risk-green-bg text-risk-green border-risk-green' },
  fail: { sym: '✗', cls: 'bg-risk-red-bg text-risk-red border-risk-red' },
  found: { sym: '!', cls: 'bg-risk-yellow-bg text-risk-yellow border-risk-yellow-accent' },
  absent: { sym: '○', cls: 'bg-white text-slate-500 border-slate-300' },
  unknown: { sym: '?', cls: 'bg-risk-gray-bg text-risk-gray border-risk-gray' },
  na: { sym: '—', cls: 'bg-risk-na-bg text-risk-na border-risk-na' },
}

export const STATUS_ORDER: CodexStatus[] = ['ok', 'fail', 'found', 'absent', 'unknown', 'na']

export function StatusIcon({ status, size = 'h-9 w-9 text-lg' }: { status: CodexStatus; size?: string }) {
  const s = STATUS_ICON[status]
  return (
    <span className={`grid shrink-0 place-items-center rounded-full border-2 font-bold ${size} ${s.cls}`} aria-hidden>
      {s.sym}
    </span>
  )
}

export function Legend() {
  const { t } = useLang()
  return (
    <div className="rounded-2xl border border-slate-200/80 bg-white p-4 text-sm shadow-sm">
      <p className="mb-2 font-semibold text-slate-800">{t.cx.legendTitle}</p>
      <ul className="grid gap-1.5 sm:grid-cols-2">
        {STATUS_ORDER.map((st) => (
          <li key={st} className="flex items-start gap-2 text-slate-700">
            <StatusIcon status={st} size="h-6 w-6 text-xs" />
            {t.cx.legend[st]}
          </li>
        ))}
      </ul>
    </div>
  )
}

const fmtDate = (d: string | null | undefined) => (d && /^\d{4}-\d{2}-\d{2}$/.test(d) ? d.split('-').reverse().join('.') : (d ?? ''))
export { fmtDate }

function Row({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-wrap justify-between gap-x-4 gap-y-0.5 border-b border-slate-100 py-1.5 last:border-0">
      <dt className="text-slate-600">{label}</dt>
      <dd className="font-medium text-slate-900">{children}</dd>
    </div>
  )
}

/** Карточка записи реестра: ЖК, застройщик, основание, стадия, даты, источник, дата обращения. */
export function RegistryCard({ reg, checkedAt }: { reg: RegistryRecord; checkedAt: string | null }) {
  const { t } = useLang()
  return (
    <div className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm">
      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">🗂 {t.reg.title}</p>
      <dl className="text-sm">
        <Row label={t.reg.complex}>{reg.name}</Row>
        <Row label={t.reg.developer}>{reg.developer || <span className="text-slate-500">{t.reg.developerNone}</span>}</Row>
        <Row label={t.reg.basis}>{t.reg.basisLabel[reg.basis_status]}</Row>
        <Row label={t.reg.stage}>{t.reg.stageLabel[reg.construction_status]}</Row>
        <Row label={t.reg.period}>
          {fmtDate(reg.valid_from)} — {reg.valid_to ? fmtDate(reg.valid_to) : t.reg.open}
        </Row>
        <Row label={t.reg.source}>
          <span className="break-all">
            <SourceRef value={reg.source_ref} />
          </span>
        </Row>
        {checkedAt && <Row label={t.reg.checked}>{fmtDate(checkedAt)}</Row>}
      </dl>
      {reg.synthetic && (
        <span className="mt-2 inline-block rounded-full border border-dashed border-slate-400 px-2 py-0.5 text-xs text-slate-600">
          {t.result.syntheticRecord}
        </span>
      )}
    </div>
  )
}

const REGISTRY_KEYS = new Set(['identified', 'not_completed', 'basis', 'developer_match'])

/** Тело пункта Кодекса: пояснение, доказательства (реестр / цитата / расчёт) или «Доказательств нет. Что уточнить». */
export function CodexItemBody({ item, result }: { item: CodexItem; result: CheckResult }) {
  const { t } = useLang()
  const reg = result.registry
  const evidence = item.evidence.filter((e) => e.type !== 'registry' || !reg)
  const showReg = !!reg && REGISTRY_KEYS.has(item.key) && item.status !== 'na'
  const note = item.note === 'textAbsent' ? t.cx.textAbsent : item.note ? t.codexNotes[item.note] : null
  const hasEvidence = evidence.length > 0 || showReg
  return (
    <div className="space-y-3">
      {note && <p className="text-sm text-slate-700">{note}</p>}
      {showReg && <RegistryCard reg={reg} checkedAt={result.checkedAt} />}
      {evidence.map((ev, i) => (
        <EvidenceDetail key={i} ev={ev} showFlag={!item.derived} aiFound={ev.type === 'text' && result.llmFlags.includes(ev.flag)} />
      ))}
      {(!hasEvidence || item.status === 'unknown' || item.status === 'absent') && (
        <p className="rounded-xl border border-dashed border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-700">
          {(hasEvidence ? '' : '') + t.cx.noEvidence.replace('{what}', t.cx.clarify[item.key])}
        </p>
      )}
    </div>
  )
}

/** Кнопка «Посмотреть на карте» (2ГИС) + запасная ссылка Google Maps. */
export function MapButton({ result }: { result: CheckResult }) {
  const { t } = useLang()
  const links = mapLinks(result.registry?.name ?? null, result.listing.address_raw)
  if (!links) return null
  return (
    <span className="inline-flex flex-wrap items-center gap-2">
      <a
        href={links.gis}
        target="_blank"
        rel="noreferrer"
        className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-brand px-4 font-semibold text-brand hover:bg-brand-soft"
      >
        📍 {t.map.open}
      </a>
      <a href={links.google} target="_blank" rel="noreferrer" className="text-sm text-slate-600 underline underline-offset-2">
        {t.map.google}
      </a>
    </span>
  )
}

/** Строка «Заявлено продавцом»: только заявления с цитатой, вопрос «Чем подтверждено?». */
export function ClaimList({ claims }: { claims: Claim[] }) {
  const { t } = useLang()
  if (!claims.length) return null
  return (
    <ul className="space-y-2">
      {claims.map((c, i) => (
        <li key={i} className="rounded-xl border border-amber-200 bg-amber-50/60 p-3 text-sm">
          <p className="flex flex-wrap items-center gap-2">
            <span className="rounded-full bg-amber-200 px-2 py-0.5 text-xs font-semibold text-amber-900">{t.claims.badge}</span>
            <span className="font-semibold text-slate-900">
              {t.claims.kinds[c.kind] ?? c.kind}
              {c.number ? ` ${t.claims.number} ${c.number}` : ''}
              {c.date ? ` ${t.claims.from} ${c.date}` : ''}
              {c.value ? `: ${c.value}` : ''}
            </span>
          </p>
          <blockquote className="mt-1 border-l-4 border-amber-400 pl-3 text-slate-800">«{c.quote}»</blockquote>
          <p className="mt-1 font-medium text-risk-yellow">{t.claims.ask}</p>
        </li>
      ))}
    </ul>
  )
}

export function MediaBlock({ media }: { media: MediaMention[] }) {
  const { t } = useLang()
  if (!media.length) return null
  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-6 shadow-sm">
      <h3 className="text-xl font-semibold">📰 {t.media.title}</h3>
      <p className="mt-1 text-sm text-slate-600">{t.media.note}</p>
      <ul className="mt-3 space-y-3">
        {media.map((m, i) => (
          <li key={i} className="rounded-xl border border-slate-200 p-3">
            <p className="text-sm text-slate-600">
              {m.outlet} · {fmtDate(m.date)}
            </p>
            <p className="font-semibold">{m.title}</p>
            {m.quote && <blockquote className="mt-1 border-l-4 border-slate-300 pl-3 text-slate-700">«{m.quote}»</blockquote>}
            <a href={m.url} target="_blank" rel="noreferrer" className="mt-1 inline-block text-brand underline underline-offset-2">
              {t.media.open}
            </a>
          </li>
        ))}
      </ul>
    </section>
  )
}
