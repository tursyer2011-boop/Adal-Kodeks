import { useRef, useState } from 'react'
import { checkListing, getExamples } from '../api'
import { ResultView } from '../components/ResultView'
import { DemoBadge } from '../components/Layout'
import { useLang } from '../lang'
import type { CheckResult, Listing } from '../types'

const num = (s: string) => {
  const v = Number(s.replace(/\s/g, '').replace(',', '.'))
  return Number.isFinite(v) && v > 0 ? v : null
}

export function Home() {
  const { t } = useLang()
  const [text, setText] = useState('')
  const [price, setPrice] = useState('')
  const [area, setArea] = useState('')
  const [address, setAddress] = useState('')
  const [showDetails, setShowDetails] = useState(false)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<CheckResult | null>(null)
  const [notice, setNotice] = useState<'empty' | 'notInDemo' | 'error' | null>(null)
  const [error, setError] = useState('')
  const exampleIdx = useRef(0)
  const example = useRef<Listing | null>(null) // дата и район примера, пока текст не изменён
  const resultRef = useRef<HTMLDivElement>(null)

  const run = async (value: string, overrides?: Partial<Listing>) => {
    if (!value.trim()) {
      setResult(null)
      setNotice('empty')
      return
    }
    setLoading(true)
    setNotice(null)
    const ex = example.current && example.current.text === value ? example.current : null
    try {
      const r = await checkListing({
        text: value,
        price_kzt: overrides?.price_kzt ?? num(price),
        area_m2: overrides?.area_m2 ?? num(area),
        address: overrides?.address_raw ?? (address || null),
        district_id: ex?.district_id ?? null,
        date: ex?.date ?? null,
      })
      setResult(r)
      if (!r) setNotice('notInDemo')
    } catch (e) {
      setResult(null)
      setError(String(e))
      setNotice('error')
    } finally {
      setLoading(false)
    }
    requestAnimationFrame(() => resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }))
  }

  const onExample = async () => {
    const { items } = await getExamples()
    if (!items.length) return
    const ex = items[exampleIdx.current++ % items.length]
    example.current = ex
    setText(ex.text)
    setPrice(ex.price_kzt ? String(ex.price_kzt) : '')
    setArea(ex.area_m2 ? String(ex.area_m2) : '')
    setAddress(ex.address_raw ?? '')
    void run(ex.text, ex)
  }

  const clear = () => {
    setText('')
    setPrice('')
    setArea('')
    setAddress('')
    example.current = null
    setResult(null)
    setNotice(null)
  }

  const field = 'min-h-12 w-full rounded-xl border border-slate-300 bg-stone-50 px-4 text-base focus:border-brand focus:outline-none'

  return (
    <div className="space-y-8">
      <section className="space-y-3">
        {result?.source === 'mock' && <DemoBadge />}
        <h1 className="text-3xl font-bold leading-tight text-slate-900 sm:text-4xl">{t.home.title}</h1>
        <p className="max-w-2xl text-lg text-slate-700">{t.home.intro}</p>
      </section>

      <form
        className="space-y-4 rounded-3xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6"
        onSubmit={(e) => {
          e.preventDefault()
          void run(text)
        }}
      >
        <label htmlFor="listing" className="block text-lg font-semibold">
          {t.home.inputLabel}
        </label>
        <textarea
          id="listing"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={t.home.placeholder}
          rows={7}
          className="w-full resize-y rounded-2xl border border-slate-300 bg-stone-50 p-4 text-lg leading-relaxed focus:border-brand focus:outline-none"
        />

        <div>
          <button
            type="button"
            onClick={() => setShowDetails((v) => !v)}
            aria-expanded={showDetails}
            className="min-h-11 text-base font-medium text-brand underline-offset-4 hover:underline"
          >
            {showDetails ? '▾' : '▸'} {t.home.details}
          </button>
          {showDetails && (
            <div className="mt-3 grid gap-3 sm:grid-cols-3">
              <label className="space-y-1 text-sm text-slate-700">
                <span>{t.home.price}</span>
                <input inputMode="numeric" value={price} onChange={(e) => setPrice(e.target.value)} className={field} />
              </label>
              <label className="space-y-1 text-sm text-slate-700">
                <span>{t.home.area}</span>
                <input inputMode="decimal" value={area} onChange={(e) => setArea(e.target.value)} className={field} />
              </label>
              <label className="space-y-1 text-sm text-slate-700">
                <span>{t.home.address}</span>
                <input value={address} onChange={(e) => setAddress(e.target.value)} className={field} />
              </label>
            </div>
          )}
        </div>

        <div className="flex flex-col gap-3 sm:flex-row">
          <button
            type="submit"
            disabled={loading}
            className="min-h-14 flex-1 rounded-2xl bg-brand px-6 text-lg font-semibold text-white hover:bg-brand/90 disabled:opacity-60 sm:flex-none sm:px-10"
          >
            {loading ? t.home.checking : t.home.check}
          </button>
          <button
            type="button"
            onClick={() => void onExample()}
            className="min-h-14 rounded-2xl border-2 border-brand px-6 text-lg font-semibold text-brand hover:bg-brand-soft"
          >
            {t.home.example}
          </button>
          {text && (
            <button type="button" onClick={clear} className="min-h-14 rounded-2xl px-6 text-lg font-medium text-slate-600 hover:bg-slate-100">
              {t.home.clear}
            </button>
          )}
        </div>
      </form>

      <div ref={resultRef} className="scroll-mt-24 space-y-4">
        {result?.source === 'mock' && (
          <p className="rounded-2xl border border-amber-300 bg-amber-50 px-5 py-3 text-amber-900">{t.home.apiOffline}</p>
        )}
        {notice && (
          <p className="rounded-2xl border border-slate-200 bg-white p-5 text-lg text-slate-700">
            {notice === 'empty' ? t.home.empty : notice === 'notInDemo' ? t.home.notInDemo : error}
          </p>
        )}
        {result && <ResultView key={`${result.listing.listing_id}-${result.prediction.risk}`} result={result} />}
      </div>
    </div>
  )
}
