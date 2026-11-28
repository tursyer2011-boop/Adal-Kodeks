// Единый слой доступа к данным. Сейчас работает на моках из src/mock/data.ts.
// Чтобы подключить реальный бэкенд, замените тела функций на fetch к API,
// сохранив сигнатуры и типы из src/types.ts.

import {
  demoErrors,
  demoMetrics,
  exampleIds,
  listings,
  marketPrices,
  missingInfo,
  predictions,
  registry,
} from './mock/data'
import type {
  CheckResult,
  ErrorExample,
  Listing,
  MetricPair,
  Prediction,
  SpecialistRow,
} from './types'

const delay = (ms = 250) => new Promise((r) => setTimeout(r, ms))

const normalize = (s: string) => s.replace(/\s+/g, ' ').trim()

function buildResult(listing: Listing, prediction: Prediction): CheckResult {
  const reg = prediction.complex_id
    ? (registry.find((r) => r.complex_id === prediction.complex_id) ?? null)
    : null
  const month = listing.date.slice(0, 7)
  const price = listing.district_id
    ? (marketPrices.find((p) => p.district_id === listing.district_id && p.month === month) ?? null)
    : null
  return {
    listing,
    prediction,
    registry: reg,
    price,
    missing: missingInfo[listing.listing_id] ?? [],
  }
}

/** Правило ТЗ 5.3: каждая цитата — точная подстрока текста объявления. */
export function invalidQuotes(listing: Listing, prediction: Prediction): string[] {
  return prediction.evidence
    .filter((e) => e.type === 'text' && !listing.text.includes(e.quote))
    .map((e) => (e.type === 'text' ? e.quote : ''))
}

/**
 * Проверить текст объявления.
 * Мок: возвращает результат только для текстов из демо-набора, иначе null.
 */
export async function checkListing(text: string): Promise<CheckResult | null> {
  await delay()
  const listing = listings.find((l) => normalize(l.text) === normalize(text))
  if (!listing) return null
  const prediction = predictions.find((p) => p.listing_id === listing.listing_id)
  if (!prediction) return null
  return buildResult(listing, prediction)
}

/** Текст примера для кнопки «Пример» (по кругу). */
export function getExampleText(index: number): string {
  const id = exampleIds[index % exampleIds.length]
  return listings.find((l) => l.listing_id === id)?.text ?? ''
}

export async function getSpecialistRows(): Promise<SpecialistRow[]> {
  await delay(150)
  return predictions.flatMap((p) => {
    const listing = listings.find((l) => l.listing_id === p.listing_id)
    if (!listing) return []
    const reg = p.complex_id ? registry.find((r) => r.complex_id === p.complex_id) : undefined
    return [
      {
        listing,
        prediction: p,
        complexName: reg?.name ?? null,
        developer: reg?.developer ?? null,
      },
    ]
  })
}

export async function getMetrics(): Promise<{ metrics: MetricPair[]; errors: ErrorExample[] }> {
  await delay(100)
  return { metrics: demoMetrics, errors: demoErrors }
}

/** Делит совет на пояснение и список вопросов (предложения, оканчивающиеся на «?»). */
export function splitAdvice(advice: string): { summary: string; questions: string[] } {
  const sentences = advice.match(/[^.?!]+[.?!]+/g)?.map((s) => s.trim()) ?? [advice]
  return {
    summary: sentences.filter((s) => !s.endsWith('?')).join(' '),
    questions: sentences.filter((s) => s.endsWith('?')),
  }
}
