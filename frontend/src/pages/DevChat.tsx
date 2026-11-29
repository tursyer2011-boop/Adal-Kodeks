// Чат с застройщиком (ДЕМО): отвечает программа строго по записи реестра. Цен и сроков не выдумывает.
import { Building2, Send } from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useLocation } from 'react-router'
import { getRegistry, type RegistryItem } from '../api'
import { fmtDate } from '../components/CodexParts'
import { SourceRef } from '../components/Evidence'
import { Logo } from '../components/Logo'
import type { Dict } from '../i18n'
import { useLang } from '../lang'

interface Msg {
  from: 'me' | 'dev'
  text: string
  source?: string | null
}

const RX = {
  basis: /разреш|рұқсат|гарант|кепіл|основан|негіз|permit|guarantee|licen|ддү|дду|үқш/i,
  stage: /сда|ввод|срок|стади|строит|салын|тапсыр|қашан|когда|complet|stage|when|deadline|ready/i,
  developer: /застройщ|құрылыс салушы|девелопер|developer|бин|бсн|\bbin\b|компан/i,
  address: /адрес|мекенжай|address|где\b|қайда|where|location|располож/i,
  price: /цен|стоим|баға|price|cost|рассроч|скид|бөліп|ипотек|mortgage|discount|instal|оплат|төле|бронь|задат/i,
}

/** Ответ только по записи реестра. Нет данных — «нужно уточнить у застройщика». */
export function devAnswer(q: string, c: RegistryItem, t: Dict): Msg[] {
  const a = t.devchat.a
  const fill = (s: string) =>
    s
      .replace('{name}', c.name)
      .replace('{developer}', c.developer ?? '')
      .replace('{address}', c.address ?? '')
      .replace('{source}', '')
      .trim()
  const out: Msg[] = []
  if (RX.basis.test(q)) {
    const key = c.basis_status === 'permit' ? 'permit' : c.basis_status === 'guarantee' ? 'guarantee' : c.basis_status === 'confirmed_absent' ? 'absent' : 'basisUnknown'
    out.push({ from: 'dev', text: fill(a[key]), source: key === 'basisUnknown' ? null : c.source_ref })
  }
  if (RX.stage.test(q)) {
    const key = c.construction_status === 'building' ? 'building' : c.construction_status === 'completed' ? 'completed' : c.construction_status === 'problem' ? 'problem' : 'stageUnknown'
    out.push({ from: 'dev', text: fill(a[key]), source: key === 'stageUnknown' ? null : c.source_ref })
  }
  if (RX.developer.test(q)) out.push({ from: 'dev', text: fill(c.developer ? a.developer : a.developerUnknown), source: c.developer ? c.source_ref : null })
  if (RX.address.test(q)) out.push({ from: 'dev', text: fill(c.address ? a.address : a.addressUnknown), source: c.address ? c.source_ref : null })
  if (RX.price.test(q)) out.push({ from: 'dev', text: a.price })
  if (!out.length) out.push({ from: 'dev', text: a.unknown })
  return out
}

function inScope(c: RegistryItem): boolean {
  if (c.construction_status === 'building' || c.construction_status === 'problem') return true
  if (c.construction_status === 'completed') return /^(2025|2026)/.test(c.valid_from ?? '')
  return false
}

export function DevChat() {
  const { t } = useLang()
  const location = useLocation()
  const incoming = (location.state ?? null) as { complexId?: string | null; question?: string } | null
  const [items, setItems] = useState<RegistryItem[]>([])
  const [err, setErr] = useState('')
  const [sel, setSel] = useState<string | null>(null)
  const [chats, setChats] = useState<Record<string, Msg[]>>({})
  const [input, setInput] = useState(incoming?.question ?? '')
  const listRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    getRegistry()
      .then(({ items }) => {
        const list = items.filter(inScope).sort((a, b) => Number(a.synthetic) - Number(b.synthetic) || a.name.localeCompare(b.name))
        setItems(list)
        const want = incoming?.complexId && list.find((c) => c.complex_id === incoming.complexId)
        setSel(want ? want.complex_id : (list[0]?.complex_id ?? null))
      })
      .catch((e) => setErr(String(e)))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const cur = useMemo(() => items.find((c) => c.complex_id === sel) ?? null, [items, sel])
  const msgs = (sel && chats[sel]) || []

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
  }, [msgs.length])

  const send = () => {
    const q = input.trim()
    if (!q || !cur) return
    setChats((prev) => ({ ...prev, [cur.complex_id]: [...(prev[cur.complex_id] ?? []), { from: 'me', text: q }, ...devAnswer(q, cur, t)] }))
    setInput('')
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-3xl font-bold text-navy">{t.devchat.title}</h1>
        <p className="mt-1 max-w-3xl text-slate-700">{t.devchat.intro}</p>
      </div>
      <p className="flex items-start gap-3 rounded-2xl border-2 border-amber-400 bg-amber-50 px-5 py-4 text-base font-semibold text-amber-900" role="note">
        <span className="rounded-lg bg-amber-400 px-2 py-0.5 text-sm text-navy">DEMO</span>
        {t.devchat.banner}
      </p>
      {err && <p className="text-risk-red">{t.devchat.loadError}</p>}

      <div className="grid gap-4 lg:grid-cols-3">
        <aside className="rounded-2xl border border-slate-200 bg-white p-3 shadow-sm lg:col-span-1">
          <p className="px-2 pt-1 font-semibold text-navy">{t.devchat.listTitle}</p>
          <p className="px-2 pb-2 text-xs text-slate-500">{t.devchat.filterNote}</p>
          {!items.length && !err && <p className="px-2 text-sm text-slate-500">{t.devchat.empty}</p>}
          <ul className="max-h-[28rem] space-y-1 overflow-y-auto">
            {items.map((c) => (
              <li key={c.complex_id}>
                <button
                  type="button"
                  data-guide="dev-item"
                  onClick={() => setSel(c.complex_id)}
                  aria-pressed={sel === c.complex_id}
                  className={`flex min-h-12 w-full items-center gap-3 rounded-xl px-2 py-2 text-left transition ${
                    sel === c.complex_id ? 'bg-brand-soft ring-1 ring-brand/30' : 'hover:bg-slate-50'
                  }`}
                >
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-navy text-white" aria-hidden>
                    <Building2 className="h-5 w-5" />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-medium text-slate-900">{c.name}</span>
                    <span className="block truncate text-xs text-slate-500">
                      {t.reg.stageLabel[c.construction_status]}
                      {c.synthetic ? ` · ${t.devchat.demoTag}` : ''}
                    </span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </aside>

        <section className="flex min-h-[32rem] flex-col overflow-hidden lg:col-span-2 rounded-2xl border border-slate-200 bg-white shadow-sm">
          {cur ? (
            <>
              <header className="flex items-center gap-3 border-b border-slate-100 bg-navy px-4 py-3 text-white">
                <Logo className="h-10 w-10" />
                <div className="min-w-0">
                  <p className="truncate font-semibold">{cur.name}</p>
                  <p className="truncate text-xs text-white/75">● {t.devchat.online}</p>
                </div>
              </header>
              <dl className="grid gap-x-6 gap-y-1 border-b border-slate-100 bg-slate-50 px-4 py-3 text-sm sm:grid-cols-2">
                <div className="flex gap-2">
                  <dt className="text-slate-500">{t.devchat.card.developer}:</dt>
                  <dd className="font-medium">{cur.developer ?? t.reg.developerNone}</dd>
                </div>
                <div className="flex gap-2">
                  <dt className="text-slate-500">{t.devchat.card.stage}:</dt>
                  <dd className="font-medium">{t.reg.stageLabel[cur.construction_status]}</dd>
                </div>
                <div className="flex gap-2">
                  <dt className="text-slate-500">{t.devchat.card.basis}:</dt>
                  <dd className="font-medium">{t.reg.basisLabel[cur.basis_status]}</dd>
                </div>
                {cur.address && (
                  <div className="flex gap-2">
                    <dt className="text-slate-500">{t.devchat.card.address}:</dt>
                    <dd className="font-medium">{cur.address}</dd>
                  </div>
                )}
                {cur.source_ref && (
                  <div className="flex gap-2 sm:col-span-2">
                    <dt className="text-slate-500">{t.devchat.card.source}:</dt>
                    <dd className="min-w-0 break-all text-xs">
                      <SourceRef value={cur.source_ref} />
                      {cur.checked_at ? ` · ${fmtDate(cur.checked_at)}` : ''}
                    </dd>
                  </div>
                )}
              </dl>
              <div ref={listRef} className="flex-1 space-y-3 overflow-y-auto bg-[#f3efe6] p-4" aria-live="polite">
                {msgs.map((m, i) => (
                  <div key={i} data-guide={m.from === 'me' ? 'dev-msg' : undefined} className={`card-in flex ${m.from === 'me' ? 'justify-end' : 'justify-start'}`}>
                    <div
                      className={`max-w-[85%] rounded-2xl px-4 py-2 shadow-sm ${m.from === 'me' ? 'rounded-br-sm bg-navy text-white' : 'rounded-bl-sm bg-white text-slate-900'}`}
                    >
                      <p className="whitespace-pre-wrap">{m.text}</p>
                      {m.source && (
                        <p className="mt-1 break-all text-xs text-slate-500">
                          🗂 <SourceRef value={m.source} />
                        </p>
                      )}
                    </div>
                  </div>
                ))}
              </div>
              <form
                className="flex gap-2 border-t border-slate-100 p-3"
                onSubmit={(e) => {
                  e.preventDefault()
                  send()
                }}
              >
                <input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder={t.devchat.placeholder}
                  aria-label={t.devchat.placeholder}
                  className="min-h-12 flex-1 rounded-xl border border-slate-300 bg-stone-50 px-3 focus:border-brand focus:outline-none"
                />
                <button
                  type="submit"
                  data-guide="dev-send"
                  disabled={!input.trim()}
                  className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-amber-500 px-4 font-semibold text-navy hover:bg-amber-400 disabled:opacity-50"
                >
                  <Send className="h-4 w-4" aria-hidden />
                  <span className="hidden sm:inline">{t.devchat.send}</span>
                </button>
              </form>
            </>
          ) : (
            <p className="m-auto p-6 text-slate-500">{t.devchat.choose}</p>
          )}
        </section>
      </div>
      <p className="text-xs text-slate-500">{t.aiDisclaimer}</p>
    </div>
  )
}
