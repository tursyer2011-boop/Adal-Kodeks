// Чат Adal AI: объясняет результат. Статусы Кодекса не меняет — заявления из сообщений идут в «Заявлено продавцом».
import { useEffect, useRef, useState } from 'react'
import { ApiError, extractClaims, sendChat } from '../api'
import { useLang } from '../lang'
import type { ChatMessage, CheckResult, Claim } from '../types'
import { ClaimList } from './CodexParts'

export function AdalChat({
  result,
  claims,
  onClaims,
  seed,
}: {
  result: CheckResult
  claims: Claim[]
  onClaims: (c: Claim[]) => void
  /** вопрос, подставленный извне (кнопка «Спросить Adal AI») */
  seed?: { text: string; n: number } | null
}) {
  const { t } = useLang()
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const listRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (seed?.text) setInput(seed.text)
  }, [seed])

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, busy])

  const send = async () => {
    const text = input.trim()
    if (!text || busy) return
    const next: ChatMessage[] = [...messages, { role: 'user', content: text }]
    setMessages(next)
    setInput('')
    setBusy(true)
    setError('')
    setNotice('')
    try {
      const r = await sendChat(next, result, claims)
      setMessages([...next, { role: 'assistant', content: r.reply }])
      if (r.claims.length) {
        onClaims(r.claims)
        setNotice(t.chat.claimsFound)
      }
    } catch (e) {
      setError(e instanceof ApiError && e.offline ? t.chat.offline : `${t.chat.error}: ${e instanceof Error ? e.message : String(e)}`)
      // заявления продавца разбираем кодом и без ИИ
      try {
        const c = await extractClaims(text)
        if (c.length) {
          onClaims(c)
          setNotice(t.chat.claimsFound)
        }
      } catch {
        /* сервер недоступен */
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm sm:p-6" aria-labelledby="adal-chat">
      <h3 id="adal-chat" className="flex items-center gap-2 text-xl font-semibold">
        <span className="grid h-8 w-8 place-items-center rounded-xl bg-violet-600 text-sm text-white" aria-hidden>
          ✦
        </span>
        {t.chat.title}
      </h3>
      <p className="mt-1 text-sm text-slate-600">{t.chat.intro}</p>

      <div ref={listRef} className="mt-4 max-h-96 space-y-3 overflow-y-auto" aria-live="polite">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
            <p
              className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-4 py-2 text-base ${
                m.role === 'user' ? 'rounded-br-sm bg-brand text-white' : 'rounded-bl-sm bg-slate-100 text-slate-900'
              }`}
            >
              {m.content}
            </p>
          </div>
        ))}
        {busy && <p className="text-sm text-slate-500">{t.chat.thinking}</p>}
      </div>

      {notice && <p className="mt-3 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-900">{notice}</p>}
      {error && <p className="mt-3 rounded-xl bg-risk-red-bg px-3 py-2 text-sm text-risk-red">{error}</p>}

      <form
        className="mt-3 flex gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          void send()
        }}
      >
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              void send()
            }
          }}
          rows={2}
          placeholder={t.chat.placeholder}
          aria-label={t.chat.placeholder}
          className="min-h-12 flex-1 resize-y rounded-xl border border-slate-300 bg-stone-50 px-3 py-2 text-base focus:border-brand focus:outline-none"
        />
        <button type="submit" disabled={busy || !input.trim()} className="min-h-12 rounded-xl bg-brand px-5 font-semibold text-white disabled:opacity-50">
          {t.chat.send}
        </button>
      </form>
      <p className="mt-3 text-xs text-slate-500">{t.aiDisclaimer}</p>
    </section>
  )
}

/** Поле «Ответ продавца» → POST /claims. */
export function SellerReply({ claims, onClaims }: { claims: Claim[]; onClaims: (c: Claim[]) => void }) {
  const { t } = useLang()
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')
  const run = async () => {
    if (!text.trim()) return
    setBusy(true)
    setMsg('')
    try {
      const c = await extractClaims(text)
      if (c.length) onClaims(c)
      else setMsg(t.claims.none)
    } catch (e) {
      setMsg(`${t.claims.error}: ${e instanceof Error ? e.message : String(e)}`)
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm sm:p-6">
      <h3 className="text-xl font-semibold">{t.claims.title}</h3>
      <p className="mt-1 text-sm text-slate-600">{t.claims.note}</p>
      <label className="mt-3 block text-sm font-medium text-slate-700">
        {t.claims.inputLabel}
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={3}
          placeholder={t.claims.placeholder}
          className="mt-1 w-full resize-y rounded-xl border border-slate-300 bg-stone-50 px-3 py-2 text-base focus:border-brand focus:outline-none"
        />
      </label>
      <button
        type="button"
        onClick={() => void run()}
        disabled={busy || !text.trim()}
        className="mt-2 min-h-11 rounded-xl border border-brand px-4 font-semibold text-brand hover:bg-brand-soft disabled:opacity-50"
      >
        {t.claims.submit}
      </button>
      {msg && <p className="mt-2 text-sm text-slate-600">{msg}</p>}
      <div className="mt-3">
        <ClaimList claims={claims} />
      </div>
    </section>
  )
}
