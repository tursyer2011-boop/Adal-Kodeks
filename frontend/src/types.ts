// Типы по формату выхода из ТЗ (раздел 5.2–5.3) и входа (5.1).

export type Risk = 'red' | 'yellow' | 'green' | 'insufficient_data' | 'not_applicable'

export type Flag =
  | 'no_permit'
  | 'unknown_object'
  | 'preliminary_contract'
  | 'early_booking'
  | 'direct_installment'
  | 'share_scheme'
  | 'developer_mismatch'
  | 'price_anomaly'
  | 'completed'

export type MatchStatus = 'matched' | 'not_found' | 'insufficient_data'
export type ConstructionScope = 'pre_completion' | 'completed' | 'unknown'
export type PriceKind = 'full' | 'deposit' | 'monthly' | 'unknown'

export interface TextEvidence {
  flag: Flag
  type: 'text'
  quote: string
}

export interface RegistryEvidence {
  flag: Flag
  type: 'registry'
  complex_id: string
  source_ref: string
  field: string
  value: string
  /** Дата записи реестра (valid_from) — для отображения. */
  date?: string
}

export interface LookupEvidence {
  flag: Flag
  type: 'lookup'
  keys: Record<string, string>
  match_status: 'not_found'
  /** Дата версии реестра, по которой выполнен поиск. */
  registry_date?: string
}

export interface CalculationEvidence {
  flag: Flag
  type: 'calculation'
  price_kzt: number
  area_m2: number
  median_kzt_m2: number
  district_id: string
  month: string
}

export type Evidence = TextEvidence | RegistryEvidence | LookupEvidence | CalculationEvidence

/** Одна строка predictions_*.jsonl */
export interface Prediction {
  listing_id: string
  complex_id: string | null
  match_status: MatchStatus
  match_confidence: number
  construction_scope: ConstructionScope
  price_kind: PriceKind
  flags: Flag[]
  risk: Risk
  evidence: Evidence[]
  advice_ru: string
  advice_kk: string
}

/** Одна строка listings_*.jsonl */
export interface Listing {
  listing_id: string
  source: string
  date: string
  text: string
  price_kzt: number | null
  area_m2: number | null
  address_raw: string | null
  district_id: string | null
}

/** Строка registry.csv (подмножество полей, нужное интерфейсу). */
export interface RegistryRecord {
  complex_id: string
  name: string
  developer: string
  construction_status: 'building' | 'problem' | 'completed' | 'unknown'
  basis_status: 'permit' | 'guarantee' | 'confirmed_absent' | 'unknown'
  valid_from: string
  valid_to: string | null
  source_ref: string
  /** учебная (синтетическая) запись, не реальный объект */
  synthetic?: boolean
}

/** Строка market_prices.csv (подмножество). */
export interface MarketPrice {
  district_id: string
  month: string
  median_kzt_m2: number
}

export type MissingKey = 'complex_name' | 'address' | 'building' | 'basis_document' | 'full_price'

/** Откуда пришли данные: реальный API или моки (API недоступен). */
export type DataSource = 'api' | 'mock'

/** Что можно передать на проверку. */
export interface CheckInput {
  text: string
  price_kzt?: number | null
  area_m2?: number | null
  address?: string | null
  district_id?: string | null
  date?: string | null
}

/** То, что api.ts отдаёт экрану результата. */
export interface CheckResult {
  listing: Listing
  prediction: Prediction
  registry: RegistryRecord | null
  price: MarketPrice | null
  missing: MissingKey[]
  source: DataSource
  /** признаки, которые добавил ИИ-слой (цитата проверена кодом) */
  llmFlags: Flag[]
  /** вызывался ли ИИ-слой для этого объявления */
  llmCalled: boolean
  /** дата самого свежего обращения к источникам реестра (YYYY-MM-DD) */
  registryDate: string | null
  /** дата обращения к источнику записи этого объекта */
  checkedAt: string | null
  /** упоминания в СМИ (data/media_mentions.csv) — не доказательство */
  media: MediaMention[]
}

/** Заявление продавца или сведения из документа: всегда «не подтверждено». */
export interface Claim {
  kind: 'permit' | 'guarantee' | 'ddu_only' | 'escrow' | 'developer'
  quote: string
  number: string | null
  date: string | null
  value: string | null
  status: 'claimed'
}

export interface MediaMention {
  complex_id: string
  outlet: string
  title: string
  url: string
  date: string
  quote: string
  comment: string
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
}

export interface DocumentCheck {
  schemes: { flag: Flag; quote: string; ai?: boolean }[]
  claims: Claim[]
  llm_used: boolean
  chars: number
  text: string
  note: string
}

export interface SpecialistRow {
  listing: Listing
  prediction: Prediction
  complexName: string | null
  developer: string | null
}

export interface MetricPair {
  key: 'match_accuracy' | 'recall_red' | 'macro_f1' | 'f1_kk' | 'risk_f1'
  ours: number
  baseline: number
}

export interface ErrorExample {
  listing_text: string
  expected: string
  got: string
  reason_key: 'paraphrase' | 'latin' | 'zero_amount' | 'unquoted_developer' | 'address_parse' | 'house_mismatch' | 'card_price'
}

export interface RealRow {
  listing_id: string
  source: string
  complex_text: string | null
  match_status: MatchStatus
  complex_id: string | null
  flags: Flag[]
  risk: Risk
  price_kind: PriceKind
  llm_diff: string[] | null
  verdict: 'ok' | 'error' | 'disputed' | null
  comment: string | null
}

export interface HardCaseBlock {
  risk_accuracy: number | null
  recall_red: number | null
  macro_f1_flags: number | null
}

export interface MetricsView {
  metrics: MetricPair[]
  errors: ErrorExample[]
  source: DataSource
  n?: number
  nKk?: number
  syntheticShare?: number
  real?: { n: number; ok: number; errors: number; disputed: number; rows: RealRow[] }
  hard?: { n: number; rules: HardCaseBlock; llm: HardCaseBlock }
}

export interface SpecialistData {
  rows: SpecialistRow[]
  dates: string[]
  source: DataSource
}

export interface BatchResult {
  processed: number
  errors: string[]
  risk_counts: Record<Risk, number>
}
