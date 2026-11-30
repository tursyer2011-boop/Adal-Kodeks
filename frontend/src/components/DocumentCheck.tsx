// ДЕМО-проверка документа (кнопка «+»). Файл читается в памяти сервера и не сохраняется.
import { useState } from 'react'
import { ApiError, checkDocument, DOC_MAX_BYTES } from '../api'
import { useLang } from '../lang'
import type { DocumentCheck as Doc } from '../types'
import { ClaimList, StatusIcon } from './CodexParts'

export function DocumentCheck({ onClose }: { onClose: () => void }) {
  const { t } = useLang()
  const [file, setFile] = useState<File | null>(null)
  const [allowLlm, setAllowLlm] = useState(false)
  const [busy, setBusy] = useState(false)
  const [res, setRes] = useState<Doc | null>(null)
  const [err, setErr] = useState('')

  const run = async () => {
    if (!file) return
    if (file.size > DOC_MAX_BYTES) {
      setRes(null)
      setErr(t.doc.tooBig)
      return
    }
    setBusy(true)
    setErr('')
    setRes(null)
    try {
      setRes(await checkDocument(file, allowLlm))
    } catch (e) {
      setErr(e instanceof ApiError && e.offline ? t.doc.offline : `${t.doc.error}: ${e instanceof Error ? e.message : String(e)}`)
    } finally {
      setBusy(false)
    }
  }

  const permits = res?.claims.filter((c) => c.kind === 'permit') ?? []
  const other = res?.claims.filter((c) => c.kind !== 'permit') ?? []

  return (
    <section className="space-y-3 rounded-2xl border-2 border-dashed border-violet-300 bg-violet-50/50 p-4 sm:p-5">
      <div className="flex items-start justify-between gap-3">
        <p className="rounded-xl bg-violet-600 px-3 py-1.5 text-sm font-semibold text-white">{t.doc.badge}</p>
        <button type="button" onClick={onClose} className="min-h-10 rounded-lg px-3 text-sm text-slate-600 hover:bg-white">
          ✕ {t.doc.close}
        </button>
      </div>
      <p className="rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-sm font-medium text-amber-900">⚠ {t.doc.warn}</p>
      <label className="block text-sm text-slate-700">
        {t.doc.choose}
        <input
          type="file"
          accept=".txt,.docx,.pdf,text/plain,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
          onChange={(e) => {
            const f = e.target.files?.[0] ?? null
            setFile(f)
            setRes(null)
            setErr(f && f.size > DOC_MAX_BYTES ? t.doc.tooBig : '')
          }}
          className="mt-1 block w-full text-sm file:mr-3 file:min-h-10 file:rounded-lg file:border-0 file:bg-brand file:px-4 file:font-semibold file:text-white"
        />
      </label>
      <label className="flex min-h-11 items-center gap-2 text-sm text-slate-800">
        <input type="checkbox" checked={allowLlm} onChange={(e) => setAllowLlm(e.target.checked)} className="h-5 w-5" />
        {t.doc.allowLlm}
      </label>
      <button
        type="button"
        onClick={() => void run()}
        disabled={!file || busy}
        className="min-h-11 rounded-xl bg-brand px-5 font-semibold text-white disabled:opacity-50"
      >
        {busy ? t.doc.reading : t.doc.check}
      </button>
      <p className="text-xs text-slate-600">
        {t.doc.notSaved} {t.doc.authenticity}
      </p>
      {err && <p className="rounded-xl bg-risk-red-bg px-3 py-2 text-sm text-risk-red">{err}</p>}

      {res && (
        <div className="space-y-3 rounded-2xl bg-white p-4 shadow-sm">
          <p className="text-sm font-semibold text-slate-700">{t.doc.authenticity}</p>
          {permits.map((c, i) => (
            <p key={i} className="flex items-start gap-2 text-base">
              <StatusIcon status="unknown" size="h-7 w-7 text-sm" />
              <span>
                {t.doc.permit.replace('{num}', c.number ? ` № ${c.number}` : '').replace('{date}', c.date ? ` ${t.claims.from} ${c.date}` : '')}
                <blockquote className="mt-1 border-l-4 border-slate-300 pl-3 text-sm text-slate-700">«{c.quote}»</blockquote>
              </span>
            </p>
          ))}
          {res.schemes.length > 0 && (
            <div>
              <p className="font-semibold">{t.doc.schemes}</p>
              <ul className="mt-1 space-y-1">
                {res.schemes.map((s, i) => (
                  <li key={i} className="text-sm">
                    <span className="font-semibold text-risk-yellow">! {t.flags[s.flag]}</span> — «{s.quote}»
                    {s.ai && <span className="ml-2 rounded-full bg-violet-100 px-2 text-xs text-violet-800">✦ {t.result.aiFound}</span>}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {other.length > 0 && (
            <div>
              <p className="mb-1 font-semibold">{t.doc.claims}</p>
              <ClaimList claims={other} />
            </div>
          )}
          {!permits.length && !res.schemes.length && !other.length && <p className="text-sm text-slate-600">{t.doc.none}</p>}
          {res.llm_used && <p className="text-xs text-violet-700">✦ {t.doc.llmUsed}</p>}
        </div>
      )}
    </section>
  )
}
