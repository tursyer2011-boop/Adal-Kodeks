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
  ChatMessage,
  Claim,
  DocumentCheck,
  MediaMention,
  CheckInput,
  CheckResult,
  DataSource,
  Flag,
  HardCaseBlock,
  Listing,
  MarketPrice,
  MetricPair,
  MetricsView,
  MissingKey,
  Prediction,
  RealRow,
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
  llm_flags?: Flag[]
  llm_called?: boolean
  registry_date?: string | null
  checked_at?: string | null
  media?: MediaMention[]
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
      llmFlags: b.llm_flags ?? [],
      llmCalled: Boolean(b.llm_called),
      registryDate: b.registry_date ?? null,
      checkedAt: b.checked_at ?? null,
      media: b.media ?? [],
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
  return { listing, prediction, registry: reg, price, missing: missingInfo[listing.listing_id] ?? [], source: 'mock', llmFlags: [], llmCalled: false, registryDate: null, checkedAt: null, media: [] }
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

/**
 * Excel для специалиста. Основной путь — оформленный файл с бэкенда (GET /specialist/export.xlsx).
 * Без API — простой файл через SheetJS из переданных строк. Возвращает имя сохранённого файла.
 */
export async function downloadSpecialistExcel(date: string, query: string, group: boolean, rows: SpecialistRow[]): Promise<string> {
  const qs = new URLSearchParams()
  if (date === 'all') qs.set('all_dates', 'true')
  else qs.set('date', date)
  if (query.trim()) qs.set('q', query.trim())
  if (group) qs.set('group_by_developer', 'true')
  try {
    const r = await fetch(`${API_URL}/specialist/export.xlsx?${qs}`)
    if (!r.ok) throw new Error(`API ${r.status}`)
    const blob = await r.blob()
    const cd = r.headers.get('Content-Disposition') ?? ''
    const name = /filename="([^"]+)"/.exec(cd)?.[1] ?? 'adal-kodeks.xlsx'
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = name
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
    return name
  } catch (e) {
    if (!(e instanceof TypeError)) throw e
    const { utils, writeFile } = await import('xlsx')
    const data = rows.map((r) => ({
      ID: r.listing.listing_id,
      Риск: r.prediction.risk,
      ЖК: r.complexName ?? '',
      Застройщик: r.developer ?? '',
      Признаки: r.prediction.flags.join(', '),
      Дата: r.listing.date.split('-').reverse().join('.'),
      Текст: r.listing.text,
    }))
    const wb = utils.book_new()
    utils.book_append_sheet(wb, utils.json_to_sheet(data), 'Объявления')
    const name = `adal-kodeks-demo.xlsx`
    writeFile(wb, name)
    return name
  }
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
  real?: { n: number; ok: number; errors: number; disputed: number; rows: RealRow[] }
  llm?: { enabled: boolean; splits?: Record<string, { n: number; rules: HardCaseBlock; rules_llm: HardCaseBlock }> }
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
      real: m.real,
      hard: m.llm?.splits?.hard_cases
        ? { n: m.llm.splits.hard_cases.n, rules: m.llm.splits.hard_cases.rules, llm: m.llm.splits.hard_cases.rules_llm }
        : undefined,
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

// ------------------------------------------------------------------ заявления продавца, чат, документ

/** Ошибка API с понятным текстом из detail.message. */
export class ApiError extends Error {
  offline: boolean
  constructor(message: string, offline = false) {
    super(message)
    this.offline = offline
  }
}

async function requestJson<T>(path: string, init: RequestInit): Promise<T> {
  let r: Response
  try {
    r = await fetch(`${API_URL}${path}`, init)
  } catch (e) {
    throw new ApiError(String(e), true)
  }
  const body = await r.json().catch(() => null)
  if (!r.ok) {
    const d = body?.detail
    throw new ApiError(typeof d === 'string' ? d : (d?.message ?? `API ${r.status}`))
  }
  return body as T
}

/** Заявления продавца с точной цитатой. Никогда не меняют статусы Кодекса. */
export async function extractClaims(text: string): Promise<Claim[]> {
  const b = await requestJson<{ claims: Claim[] }>('/claims', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })
  return b.claims
}

/** Чат Adal AI: история + результат проверки как контекст. */
export async function sendChat(
  messages: ChatMessage[],
  result: CheckResult,
  claims: Claim[],
): Promise<{ reply: string; lang: string; claims: Claim[]; disclaimer: string }> {
  const context = {
    listing_text: result.listing.text,
    listing_date: result.listing.date,
    prediction: result.prediction,
    registry: result.registry,
    seller_claims: claims,
    media: result.media,
  }
  return requestJson('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ messages, context }),
  })
}

/** ДЕМО-проверка документа: текст читается в памяти сервера, файл не сохраняется. */
/** Лимит размера документа (такой же в бэкенде). */
export const DOC_MAX_BYTES = 5 * 1024 * 1024

export async function checkDocument(file: File, allowLlm: boolean): Promise<DocumentCheck> {
  const qs = new URLSearchParams({ filename: file.name, allow_llm: allowLlm ? 'true' : 'false' })
  return requestJson<DocumentCheck>(`/document?${qs}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/octet-stream' },
    body: file,
  })
}

/** Ссылки на карту: поиск по названию ЖК и адресу. */
export function mapLinks(name: string | null, address: string | null): { gis: string; google: string } | null {
  const q = [name ? `ЖК ${name}` : null, address, 'Актау'].filter(Boolean).join(', ')
  if (!name && !address) return null
  return {
    gis: `https://2gis.kz/aktau/search/${encodeURIComponent(q)}`,
    google: `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(q)}`,
  }
}

// ------------------------------------------------------------------ реестр (чат с застройщиком)

export interface RegistryItem {
  complex_id: string
  name: string
  developer: string | null
  construction_status: RegistryRecord['construction_status']
  basis_status: RegistryRecord['basis_status']
  valid_from: string | null
  valid_to: string | null
  source_ref: string | null
  address: string | null
  checked_at: string | null
  synthetic: boolean
}

export async function getRegistry(): Promise<{ items: RegistryItem[]; source: DataSource }> {
  try {
    const b = await request<{ items: RegistryItem[] }>('/registry')
    return { items: b.items, source: 'api' }
  } catch {
    return {
      items: mockRegistry.map((r) => ({
        complex_id: r.complex_id,
        name: r.name,
        developer: r.developer || null,
        construction_status: r.construction_status,
        basis_status: r.basis_status,
        valid_from: r.valid_from,
        valid_to: r.valid_to,
        source_ref: r.source_ref,
        address: null,
        checked_at: null,
        synthetic: true,
      })),
      source: 'mock',
    }
  }
}

// ------------------------------------------------------------------ автообновление реестра (специалист)

export interface RefreshEvent {
  id: string
  ts: string
  type: string
  complex_id?: string
  old?: string
  new?: string
  url?: string
  quote?: string
  reason?: string
  rolled_back?: boolean
}
export interface RefreshSuggestion {
  id: string
  ts: string
  complex_id: string
  url: string
  quote: string
  reason: string
  candidate?: string
}
export interface RefreshStatus {
  last_run: string | null
  running: boolean
  registry_date: string | null
  sources: { source_id: string; type: string; name: string; url: string; status: string; note: string }[]
  log: RefreshEvent[]
  suggestions: RefreshSuggestion[]
}

export async function getRefreshStatus(): Promise<RefreshStatus> {
  return requestJson<RefreshStatus>('/refresh/status', { method: 'GET' })
}
export async function runRefresh(): Promise<{ items: number; media_added: number; auto_updates: number; suggestions: number }> {
  return (await requestJson<{ summary: { items: number; media_added: number; auto_updates: number; suggestions: number } }>('/refresh/run', { method: 'POST' })).summary
}
export async function rollbackRefresh(id: string): Promise<void> {
  await requestJson(`/refresh/rollback/${encodeURIComponent(id)}`, { method: 'POST' })
}

// ------------------------------------------------------------------ заявки на добавление ЖК и каталог

export interface ComplexRequest {
  id: string
  ts: string
  name: string
  address: string
  developer: string
  comment: string
  status: 'new' | 'added'
  complex_id: string | null
}

export async function requestComplex(body: { name: string; address?: string; developer?: string; comment?: string }): Promise<ComplexRequest> {
  return requestJson<ComplexRequest>('/requests', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
}
export async function getRequests(): Promise<ComplexRequest[]> {
  return (await requestJson<{ items: ComplexRequest[] }>('/requests', { method: 'GET' })).items
}
export async function addRequestToRegistry(
  id: string,
  body: { name: string; developer: string; address: string; source_url: string; accessed: string },
): Promise<ComplexRequest> {
  return requestJson<ComplexRequest>(`/requests/${encodeURIComponent(id)}/add`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export interface CatalogItem {
  complex_id: string
  name: string
  developer: string | null
  address: string | null
  construction_status: RegistryRecord['construction_status']
  basis_status: RegistryRecord['basis_status']
  valid_from: string | null
  source_ref: string | null
  checked_at: string | null
  listings: number
  links: { complex_id: string; type: string; url: string; source: string }[]
  added_by_request: boolean
}
export async function getCatalog(): Promise<{ count: number; items: CatalogItem[]; registry_date: string | null }> {
  return requestJson('/catalog', { method: 'GET' })
}
