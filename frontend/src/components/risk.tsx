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

export function RiskCard({ risk }: { risk: Risk }) {
  const { t } = useLang()
  const s = RISK_STYLE[risk]
  return (
    <section className={`rounded-3xl border-l-8 border p-6 sm:p-8 ${s.card}`} aria-live="polite">
      <p className="text-sm font-medium uppercase tracking-wide text-slate-600">{t.risk.caption}</p>
      <div className="mt-2 flex items-center gap-3">
        <span className={`h-6 w-6 shrink-0 rounded-full ${s.dot}`} aria-hidden />
        <h2 className={`text-3xl font-bold sm:text-4xl ${s.text}`}>{t.risk.labels[risk]}</h2>
      </div>
      <p className="mt-3 text-lg text-slate-800">{t.risk.hints[risk]}</p>
      <p className="mt-4 text-sm text-slate-600">{t.risk.disclaimer}</p>
    </section>
  )
}
