import { useRef, useState } from 'react'
import { checkListing, getExampleText } from '../api'
import { ResultView } from '../components/ResultView'
import { DemoBadge } from '../components/Layout'
import { useLang } from '../lang'
import type { CheckResult } from '../types'

export function Home() {
  const { t } = useLang()
  const [text, setText] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<CheckResult | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const exampleIdx = useRef(0)
  const resultRef = useRef<HTMLDivElement>(null)

  const run = async (value: string) => {
    if (!value.trim()) {
      setResult(null)
      setNotice('empty')
      return
    }
    setLoading(true)
    setNotice(null)
    const r = await checkListing(value)
    setLoading(false)
    setResult(r)
    if (!r) setNotice('notInDemo')
    requestAnimationFrame(() => resultRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }))
  }

  const example = () => {
    const ex = getExampleText(exampleIdx.current++)
    setText(ex)
    void run(ex)
  }

  return (
    <div className="space-y-8">
      <section className="space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <DemoBadge />
        </div>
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
            onClick={example}
            className="min-h-14 rounded-2xl border-2 border-brand px-6 text-lg font-semibold text-brand hover:bg-brand-soft"
          >
            {t.home.example}
          </button>
          {text && (
            <button
              type="button"
              onClick={() => {
                setText('')
                setResult(null)
                setNotice(null)
              }}
              className="min-h-14 rounded-2xl px-6 text-lg font-medium text-slate-600 hover:bg-slate-100"
            >
              {t.home.clear}
            </button>
          )}
        </div>
      </form>

      <div ref={resultRef} className="scroll-mt-24">
        {notice && (
          <p className="rounded-2xl border border-slate-200 bg-white p-5 text-lg text-slate-700">
            {notice === 'empty' ? t.home.empty : t.home.notInDemo}
          </p>
        )}
        {result && <ResultView key={result.listing.listing_id} result={result} />}
      </div>
    </div>
  )
}
