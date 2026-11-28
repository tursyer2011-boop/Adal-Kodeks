// Единый слой доступа к данным.
// Основной режим — реальный API бэкенда (backend/api, FastAPI). Адрес: VITE_API_URL (по умолчанию http://localhost:8000).
// Если API недоступен (сетевая ошибка), функции возвращают демо-данные из src/mock/data.ts с source = 'mock'.

import {
  demoMetrics,
  exampleIds,
  knownErrors,
  listings as mockListings,
  marketPrices,
  missingInfo,
  predictions as mockPredictions,
  registry as mockRegistry,
} from './mock/data'
import type {
  BatchResult,
  CheckInput,
  CheckResult,
  DataSource,
  Listing,
  MarketPrice,
  MetricPair,
  MetricsView,
  MissingKey,
  Prediction,
  RegistryRecord,
  SpecialistData,
  SpecialistRow,
} from './types'

export const API_URL = ((import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000').replace(/\/$/, '')

class NetworkError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let r: Response
  try {
    r = await fetch(`${API_URL}${path}`, init)
  } catch (e) {
    throw new NetworkError(String(e))
  }
  if (!r.ok) {
    const body = await r.text()
    throw new Error(`API ${r.status}: ${body}`)
  }
  return (await r.json()) as T
}

const MISSING_KEYS: MissingKey[] = ['complex_name', 'address', 'building', 'basis_document', 'full_price']
const normalize = (s: string) => s.replace(/\s+/g, ' ').trim()

/** Правило ТЗ 5.3: каждая цитата — точная подстрока текста объявления. */
export function invalidQuotes(listing: Listing, prediction: Prediction): string[] {
  return prediction.evidence
    .filter((e) => e.type === 'text' && !listing.text.includes(e.quote))
    .map((e) => (e.type === 'text' ? e.quote : ''))
}

// ------------------------------------------------------------------ проверка объявления

interface ApiCheckResponse {
  prediction: Prediction
  listing: Listing
  object: null | {
    complex_id: string
    name: string
    developer: string | null
    construction_status: RegistryRecord['construction_status']
    basis_status: RegistryRecord['basis_status']
    source_ref: string | null
    valid_from: string | null
    valid_to: string | null
    synthetic: boolean
  }
  missing_ui: string[]
  price: MarketPrice | null
}

export async function checkListing(input: CheckInput): Promise<CheckResult | null> {
  try {
    const b = await request<ApiCheckResponse>('/check', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: input.text,
        price_kzt: input.price_kzt || null,
        area_m2: input.area_m2 || null,
        address: input.address || null,
        district_id: input.district_id || null,
        date: input.date || null,
      }),
    })
    const o = b.object
    const registry: RegistryRecord | null = o
      ? {
          complex_id: o.complex_id,
          name: o.name,
          developer: o.developer ?? '',
          construction_status: o.construction_status,
          basis_status: o.basis_status,
          valid_from: o.valid_from ?? '',
          valid_to: o.valid_to || null,
          source_ref: o.source_ref ?? '',
          synthetic: o.synthetic,
        }
      : null
    const prediction: Prediction = {
      ...b.prediction,
      evidence: b.prediction.evidence.map((e) =>
        e.type === 'registry' && registry && e.complex_id === registry.complex_id ? { ...e, date: registry.valid_from } : e,
      ),
    }
    return {
      listing: b.listing,
      prediction,
      registry,
      price: b.price,
      missing: b.missing_ui.filter((m): m is MissingKey => (MISSING_KEYS as string[]).includes(m)),
      source: 'api',
    }
  } catch (e) {
    if (e instanceof NetworkError) return mockCheck(input.text)
    throw e
  }
}

function mockCheck(text: string): CheckResult | null {
  const listing = mockListings.find((l) => normalize(l.text) === normalize(text))
  const prediction = listing && mockPredictions.find((p) => p.listing_id === listing.listing_id)
  if (!listing || !prediction) return null
  const reg = prediction.complex_id ? (mockRegistry.find((r) => r.complex_id === prediction.complex_id) ?? null) : null
  const month = listing.date.slice(0, 7)
  const price = listing.district_id
    ? (marketPrices.find((p) => p.district_id === listing.district_id && p.month === month) ?? null)
    : null
  return { listing, prediction, registry: reg, price, missing: missingInfo[listing.listing_id] ?? [], source: 'mock' }
}

// ------------------------------------------------------------------ примеры

let examplesCache: { items: Listing[]; source: DataSource } | null = null

export async function getExamples(): Promise<{ items: Listing[]; source: DataSource }> {
  if (examplesCache) return examplesCache
  try {
    const b = await request<{ items: Listing[] }>('/examples')
    examplesCache = { items: b.items, source: 'api' }
  } catch {
    const items = exampleIds.flatMap((id) => mockListings.filter((l) => l.listing_id === id))
    examplesCache = { items, source: 'mock' }
  }
  return examplesCache
}

// ------------------------------------------------------------------ специалист

interface ApiSpecialistRow {
  listing: Listing
  prediction: Prediction
  complex_name: string | null
  developer: string | null
}

/** date: конкретная дата YYYY-MM-DD или 'all' (все даты). */
export async function getSpecialistRows(date: string = 'all'): Promise<SpecialistData> {
  try {
    const qs = date === 'all' ? 'all_dates=true' : `date=${encodeURIComponent(date)}`
    const b = await request<{ rows: ApiSpecialistRow[]; available_dates: string[] }>(`/specialist?${qs}`)
    return {
      rows: b.rows.map((r) => ({ listing: r.listing, prediction: r.prediction, complexName: r.complex_name, developer: r.developer })),
      dates: b.available_dates,
      source: 'api',
    }
  } catch (e) {
    if (!(e instanceof NetworkError)) throw e
    const rows: SpecialistRow[] = mockPredictions.flatMap((p) => {
      const listing = mockListings.find((l) => l.listing_id === p.listing_id)
      if (!listing || (date !== 'all' && listing.date !== date)) return []
      const reg = p.complex_id ? mockRegistry.find((r) => r.complex_id === p.complex_id) : undefined
      return [{ listing, prediction: p, complexName: reg?.name ?? null, developer: reg?.developer ?? null }]
    })
    return { rows, dates: [...new Set(mockListings.map((l) => l.date))].sort(), source: 'mock' }
  }
}

/** Загрузка JSONL-файла объявлений (формат listings_*.jsonl). Работает только с API. */
export async function uploadBatch(file: File): Promise<BatchResult> {
  const fd = new FormData()
  fd.append('file', file)
  return request<BatchResult>('/batch', { method: 'POST', body: fd })
}

// ------------------------------------------------------------------ метрики

interface ApiMetricBlock {
  match_accuracy: number | null
  recall_red: number | null
  macro_f1_flags: number | null
  weighted_f1_risk: number | null
}
interface ApiMetrics {
  n: number
  n_kk_mixed: number
  synthetic_share: number
  metrics: Record<'all' | 'kk_mixed', { ours: ApiMetricBlock; baseline: ApiMetricBlock }>
}

export async function getMetrics(): Promise<MetricsView> {
  try {
    const m = await request<ApiMetrics>('/metrics')
    const all = m.metrics.all
    const kk = m.metrics.kk_mixed
    const pair = (key: MetricPair['key'], o: number | null, b: number | null): MetricPair => ({ key, ours: o ?? 0, baseline: b ?? 0 })
    return {
      metrics: [
        pair('match_accuracy', all.ours.match_accuracy, all.baseline.match_accuracy),
        pair('recall_red', all.ours.recall_red, all.baseline.recall_red),
        pair('macro_f1', all.ours.macro_f1_flags, all.baseline.macro_f1_flags),
        pair('risk_f1', all.ours.weighted_f1_risk, all.baseline.weighted_f1_risk),
        pair('f1_kk', kk.ours.weighted_f1_risk, kk.baseline.weighted_f1_risk),
      ],
      errors: knownErrors,
      source: 'api',
      n: m.n,
      nKk: m.n_kk_mixed,
      syntheticShare: m.synthetic_share,
    }
  } catch {
    return { metrics: demoMetrics, errors: knownErrors, source: 'mock' }
  }
}

// ------------------------------------------------------------------ советы

/** Делит совет на пояснение и список вопросов (предложения, оканчивающиеся на «?»). */
export function splitAdvice(advice: string): { summary: string; questions: string[] } {
  const sentences = advice.match(/[^.?!]+[.?!]+/g)?.map((s) => s.trim()) ?? [advice]
  return {
    summary: sentences.filter((s) => !s.endsWith('?')).join(' '),
    questions: sentences.filter((s) => s.endsWith('?')),
  }
}
