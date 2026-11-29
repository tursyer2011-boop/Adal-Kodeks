import { GraduationCap } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { checkListing, getExamples } from '../api'
import { ResultView } from '../components/ResultView'
import { DocumentCheck } from '../components/DocumentCheck'
import { useGuide } from '../components/Guide'
import { DemoBadge } from '../components/Layout'
import { useLang } from '../lang'
import type { CheckResult, Listing } from '../types'

const HOW_ICONS = [
  'M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3',
  'M9 12l2 2 4-4M12 3l7 4v5c0 4.5-3 8-7 9-4-1-7-4.5-7-9V7l7-4z',
  'M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.4-4 8-9 8a9.9 9.9 0 01-4-.8L3 20l1.4-3.7A7.6 7.6 0 013 12c0-4.4 4-8 9-8s9 3.6 9 8z',
]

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
  const [showDoc, setShowDoc] = useState(false)
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<CheckResult | null>(null)
  const [notice, setNotice] = useState<'empty' | 'notInDemo' | 'error' | null>(null)
  const [error, setError] = useState('')
  const exampleIdx = useRef(0)
  const example = useRef<Listing | null>(null) // дата и район примера, пока текст не изменён
  const resultRef = useRef<HTMLDivElement>(null)
  const guide = useGuide()

  // гид: «Подставить пример» — только вставляет текст, проверку запускает пользователь
  useEffect(() => {
    const fill = async () => {
      const { items } = await getExamples()
      const ex = items[0]
      if (!ex) return
      example.current = ex
      setText(ex.text)
      setPrice(ex.price_kzt ? String(ex.price_kzt) : '')
      setArea(ex.area_m2 ? String(ex.area_m2) : '')
      setAddress(ex.address_raw ?? '')
      setResult(null)
    }
    const h = () => void fill()
    window.addEventListener('adal-guide-example', h)
    return () => window.removeEventListener('adal-guide-example', h)
  }, [])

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

      <section aria-labelledby="how" className="rounded-2xl border border-brand/15 bg-brand-soft/60 p-5 sm:p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 id="how" className="text-lg font-semibold text-brand">{t.home.howTitle}</h2>
          <button
            type="button"
            onClick={() => {
              setResult(null)
              guide.start()
            }}
            className="inline-flex min-h-11 items-center gap-2 rounded-xl bg-amber-500 px-4 font-semibold text-navy shadow-sm hover:bg-amber-400"
          >
            <GraduationCap className="h-5 w-5" aria-hidden /> {t.flow.start}
          </button>
        </div>
        <ol className="grid gap-4 sm:grid-cols-3">
          {t.home.howSteps.map((step, i) => (
            <li key={i} className="flex gap-3 rounded-2xl bg-white p-4 shadow-sm">
              <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-brand text-white" aria-hidden>
                <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
                  <path d={HOW_ICONS[i]} />
                </svg>
              </span>
              <p className="text-base text-slate-800">
                <span className="mr-1 font-bold text-brand">{i + 1}.</span>
                {step}
              </p>
            </li>
          ))}
        </ol>
      </section>

      <form
        className="space-y-4 rounded-2xl border border-slate-200/80 bg-white shadow-sm p-4 shadow-sm sm:p-6"
        onSubmit={(e) => {
          e.preventDefault()
          void run(text)
        }}
      >
        <div className="flex items-center justify-between gap-3">
          <label htmlFor="listing" className="block text-lg font-semibold">
            {t.home.inputLabel}
          </label>
          <button
            type="button"
            onClick={() => setShowDoc((v) => !v)}
            aria-expanded={showDoc}
            title={t.doc.button}
            className="inline-flex min-h-11 items-center gap-2 rounded-xl border border-violet-300 px-3 font-semibold text-violet-700 hover:bg-violet-50"
          >
            <span className="grid h-7 w-7 place-items-center rounded-lg bg-violet-600 text-lg leading-none text-white" aria-hidden>
              +
            </span>
            <span className="hidden sm:inline">{t.doc.button}</span>
          </button>
        </div>
        {showDoc && <DocumentCheck onClose={() => setShowDoc(false)} />}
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
            data-guide="check-btn"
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
          <p className="rounded-2xl border border-slate-200/80 bg-white shadow-sm p-5 text-lg text-slate-700">
            {notice === 'empty' ? t.home.empty : notice === 'notInDemo' ? t.home.notInDemo : error}
          </p>
        )}
        {result && <ResultView key={`${result.listing.listing_id}-${result.prediction.risk}`} result={result} />}
      </div>
    </div>
  )
}
