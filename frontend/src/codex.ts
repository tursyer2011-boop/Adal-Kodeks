// Отображение результата проверки в 9 пунктов Кодекса.
// Это только представление: решение (flags, risk) приходит от бэкенда.
// Правило: ✗ — только нарушение, подтверждённое компетентным источником (no_permit = confirmed_absent).
// Схема, которую продавец сам предлагает, — «найдено в тексте» (!), с цитатой.
// Схема не найдена — «не обнаружено в тексте» (○): отсутствие фразы не доказывает отсутствие схемы.

import type { CodexKey, Dict } from './i18n'
import type { CalculationEvidence, CheckResult, Evidence, Flag, RegistryEvidence } from './types'

export type CodexStatus = 'ok' | 'fail' | 'found' | 'absent' | 'unknown' | 'na'
export type CodexNote = 'completedNa' | 'priceNotFull' | 'priceNoMedian' | 'noRegistry' | 'basisUnknown' | 'textClean' | 'textAbsent'

export interface CodexItem {
  key: CodexKey
  status: CodexStatus
  evidence: Evidence[]
  note?: CodexNote
  /** evidence собран интерфейсом из реестра/цен (не из prediction) — код флага не показываем */
  derived?: boolean
}

const byFlag = (r: CheckResult, ...flags: Flag[]) =>
  r.prediction.evidence.filter((e) => flags.includes(e.flag))

function registryEv(r: CheckResult, field: 'construction_status' | 'basis_status' | 'complex_id'): RegistryEvidence[] {
  const reg = r.registry
  if (!reg) return []
  return [
    {
      flag: 'completed',
      type: 'registry',
      complex_id: reg.complex_id,
      source_ref: reg.source_ref,
      field,
      value: field === 'complex_id' ? reg.name : reg[field],
      date: reg.valid_from,
    },
  ]
}

export function buildCodex(r: CheckResult): CodexItem[] {
  const p = r.prediction
  const has = (f: Flag) => p.flags.includes(f)
  const matched = p.match_status === 'matched'
  const completed = p.construction_scope === 'completed'
  const preCompletion = p.construction_scope === 'pre_completion'

  const identified: CodexItem = matched
    ? { key: 'identified', status: 'ok', evidence: registryEv(r, 'complex_id'), derived: true }
    : { key: 'identified', status: 'unknown', evidence: byFlag(r, 'unknown_object'), note: 'noRegistry' }

  const notCompleted: CodexItem = completed
    ? { key: 'not_completed', status: 'na', evidence: byFlag(r, 'completed'), note: 'completedNa' }
    : preCompletion
      ? { key: 'not_completed', status: 'ok', evidence: registryEv(r, 'construction_status'), derived: true }
      : { key: 'not_completed', status: 'unknown', evidence: [], note: 'noRegistry' }

  let basis: CodexItem
  if (completed) basis = { key: 'basis', status: 'na', evidence: [], note: 'completedNa' }
  else if (has('no_permit')) basis = { key: 'basis', status: 'fail', evidence: byFlag(r, 'no_permit') }
  else if (r.registry && (r.registry.basis_status === 'permit' || r.registry.basis_status === 'guarantee'))
    basis = { key: 'basis', status: 'ok', evidence: registryEv(r, 'basis_status'), derived: true }
  else if (r.registry) basis = { key: 'basis', status: 'unknown', evidence: registryEv(r, 'basis_status'), note: 'basisUnknown', derived: true }
  else basis = { key: 'basis', status: 'unknown', evidence: [], note: 'noRegistry' }

  const scheme = (key: CodexKey, flag: Flag): CodexItem => {
    if (has(flag)) return { key, status: 'found', evidence: byFlag(r, flag) }
    if (completed) return { key, status: 'na', evidence: [], note: 'completedNa' }
    return { key, status: 'absent', evidence: [], note: 'textAbsent' }
  }

  const developer: CodexItem = has('developer_mismatch')
    ? { key: 'developer_match', status: 'found', evidence: byFlag(r, 'developer_mismatch') }
    : matched
      ? { key: 'developer_match', status: 'ok', evidence: registryEv(r, 'complex_id'), derived: true }
      : { key: 'developer_match', status: 'unknown', evidence: [], note: 'noRegistry' }

  let price: CodexItem
  if (has('price_anomaly')) {
    price = { key: 'price_ok', status: 'found', evidence: byFlag(r, 'price_anomaly') }
  } else if (p.price_kind !== 'full') {
    price = { key: 'price_ok', status: 'unknown', evidence: [], note: 'priceNotFull' }
  } else if (r.price && r.listing.price_kzt && r.listing.area_m2 && r.listing.area_m2 > 0) {
    const calc: CalculationEvidence = {
      flag: 'price_anomaly',
      type: 'calculation',
      price_kzt: r.listing.price_kzt,
      area_m2: r.listing.area_m2,
      median_kzt_m2: r.price.median_kzt_m2,
      district_id: r.price.district_id,
      month: r.price.month,
    }
    price = { key: 'price_ok', status: 'ok', evidence: [calc], derived: true }
  } else {
    price = { key: 'price_ok', status: 'unknown', evidence: [], note: 'priceNoMedian' }
  }

  return [
    identified,
    notCompleted,
    basis,
    scheme('no_preliminary', 'preliminary_contract'),
    scheme('no_booking', 'early_booking'),
    scheme('no_direct', 'direct_installment'),
    scheme('no_share', 'share_scheme'),
    developer,
    price,
  ]
}

const SCHEME_FLAGS: Flag[] = ['preliminary_contract', 'early_booking', 'direct_installment', 'share_scheme']

/** Одна строка причины под цветом — из флагов и статуса сопоставления (только представление). */
export function riskReason(r: CheckResult, t: Dict): string {
  const p = r.prediction
  const names = (fs: Flag[]) => fs.map((f) => t.flags[f]).join(', ')
  const yellowFlags = p.flags.filter((f) => f !== 'completed' && f !== 'unknown_object')
  switch (p.risk) {
    case 'red':
      return t.reason.red.replace('{flags}', names(p.flags.filter((f) => SCHEME_FLAGS.includes(f))))
    case 'yellow':
      if (p.construction_scope === 'completed') return t.reason.naYellow.replace('{flags}', names(yellowFlags))
      if (yellowFlags.length) return t.reason.yellowFlags.replace('{flags}', names(yellowFlags))
      return t.reason.yellowProblem
    case 'green':
      return t.reason.green
    case 'not_applicable':
      return t.reason.na
    default:
      if (p.match_status === 'not_found') return t.reason.notFound
      if (p.match_status === 'insufficient_data')
        return t.reason.insufficientMatch.replace('{missing}', r.missing.filter((m) => m !== 'basis_document').map((m) => t.missing[m].toLowerCase()).join(', ') || t.missing.complex_name.toLowerCase())
      if (p.construction_scope === 'unknown') return t.reason.insufficientStage
      return t.reason.insufficientBasis
  }
}
