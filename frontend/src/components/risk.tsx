import { useLang } from '../lang'
import type { Risk } from '../types'

export const RISK_ORDER: Risk[] = ['red', 'yellow', 'insufficient_data', 'green', 'not_applicable']

export const RISK_STYLE: Record<Risk, { card: string; dot: string; chip: string; text: string }> = {
  red: {
    card: 'bg-risk-red-bg border-risk-red',
    dot: 'bg-risk-red',
    chip: 'bg-risk-red text-white',
    text: 'text-risk-red',
  },
  yellow: {
    card: 'bg-risk-yellow-bg border-risk-yellow-accent',
    dot: 'bg-risk-yellow-accent',
    chip: 'bg-risk-yellow-accent text-slate-900',
    text: 'text-risk-yellow',
  },
  green: {
    card: 'bg-risk-green-bg border-risk-green',
    dot: 'bg-risk-green',
    chip: 'bg-risk-green text-white',
    text: 'text-risk-green',
  },
  insufficient_data: {
    card: 'bg-risk-gray-bg border-risk-gray',
    dot: 'bg-risk-gray',
    chip: 'bg-risk-gray text-white',
    text: 'text-risk-gray',
  },
  not_applicable: {
    card: 'bg-risk-na-bg border-risk-na',
    dot: 'bg-risk-na',
    chip: 'bg-risk-na text-white',
    text: 'text-risk-na',
  },
}

export function RiskChip({ risk }: { risk: Risk }) {
  const { t } = useLang()
  return (
    <span className={`inline-flex items-center whitespace-nowrap rounded-full px-3 py-1 text-sm font-semibold ${RISK_STYLE[risk].chip}`}>
      {t.risk.labels[risk]}
    </span>
  )
}

const RISK_ICON: Record<Risk, string> = {
  red: 'M12 9v4m0 4h.01M10.3 3.9L1.8 18a2 2 0 001.7 3h17a2 2 0 001.7-3L13.7 3.9a2 2 0 00-3.4 0z',
  yellow: 'M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z',
  green: 'M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z',
  insufficient_data: 'M8.2 9a4 4 0 017.6 1.5c0 2-3 2.5-3 4.5m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z',
  not_applicable: 'M3 10l9-7 9 7v10a1 1 0 01-1 1h-5v-6H9v6H4a1 1 0 01-1-1V10z',
}

export function RiskIcon({ risk, className = 'h-8 w-8' }: { risk: Risk; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d={RISK_ICON[risk]} />
    </svg>
  )
}

export function RiskCard({ risk, reason }: { risk: Risk; reason?: string }) {
  const { t } = useLang()
  const s = RISK_STYLE[risk]
  return (
    <section data-guide="risk-card" className={`card-in rounded-2xl border-l-8 border p-6 shadow-sm sm:p-8 ${s.card} ${risk === 'red' || risk === 'yellow' ? 'risk-pulse ' + s.text : ''}`} aria-live="polite">
      <p className="text-sm font-medium uppercase tracking-wide text-slate-600">{t.risk.caption}</p>
      <div className="mt-2 flex items-center gap-3">
        <span className={`grid h-12 w-12 shrink-0 place-items-center rounded-2xl ${risk === 'yellow' ? 'text-slate-900' : 'text-white'} ${s.dot}`}>
          <RiskIcon risk={risk} className="h-7 w-7" />
        </span>
        <h2 className={`text-3xl font-bold sm:text-4xl ${s.text}`}>{t.risk.labels[risk]}</h2>
      </div>
      <p className="mt-3 text-lg text-slate-800">{reason ?? t.risk.hints[risk]}</p>
      <p className="mt-4 text-sm text-slate-600">{t.risk.disclaimer}</p>
    </section>
  )
}
