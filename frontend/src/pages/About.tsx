import { BookOpen, ClipboardPaste, DatabaseZap, GraduationCap, type LucideIcon } from 'lucide-react'
import { useNavigate } from 'react-router'
import { Reveal } from '../components/anim'
import { useGuide } from '../components/Guide'
import { useLang } from '../lang'

const FLOW_ICONS: LucideIcon[] = [ClipboardPaste, DatabaseZap, BookOpen]

/** Анимированная схема из 3 шагов: вставляете текст → сверка с реестром → книга. */
function Flow() {
  const { t } = useLang()
  const navigate = useNavigate()
  const guide = useGuide()
  return (
    <section className="rounded-2xl border border-navy/10 bg-white p-6 shadow-sm sm:p-8">
      <h2 className="text-2xl font-bold text-navy">{t.flow.title}</h2>
      <ol className="relative mt-6 grid gap-6 md:grid-cols-3">
        <svg className="pointer-events-none absolute left-0 top-10 hidden h-4 w-full md:block" preserveAspectRatio="none" viewBox="0 0 100 4" aria-hidden>
          <line x1="16" y1="2" x2="84" y2="2" stroke="#f59e0b" strokeWidth="0.6" className="flow-line" vectorEffect="non-scaling-stroke" style={{ strokeWidth: 3 }} />
        </svg>
        {t.flow.steps.map((s, i) => {
          const Icon = FLOW_ICONS[i]
          return (
            <li key={s.title} className="flow-step relative flex flex-col items-center text-center" style={{ animationDelay: `${i * 350}ms` }}>
              <span className="relative z-10 grid h-20 w-20 place-items-center rounded-2xl bg-navy text-white shadow-lg shadow-navy/20">
                <Icon className="h-9 w-9" aria-hidden />
                <span className="absolute -right-2 -top-2 grid h-8 w-8 place-items-center rounded-full bg-amber-500 text-sm font-bold text-navy">{i + 1}</span>
              </span>
              <h3 className="mt-4 text-lg font-semibold text-navy">{s.title}</h3>
              <p className="mt-1 max-w-xs text-slate-700">{s.text}</p>
            </li>
          )
        })}
      </ol>
      <div className="mt-8 flex justify-center">
        <button
          type="button"
          onClick={() => {
            navigate('/')
            guide.start()
          }}
          className="inline-flex min-h-12 items-center gap-2 rounded-xl bg-amber-500 px-6 text-lg font-semibold text-navy shadow hover:bg-amber-400"
        >
          <GraduationCap className="h-5 w-5" aria-hidden /> {t.flow.start}
        </button>
      </div>
    </section>
  )
}

export function About() {
  const { t } = useLang()
  return (
    <div className="space-y-10">
      <section className="space-y-3">
        <h1 className="text-3xl font-bold text-navy">{t.about.title}</h1>
        <p className="max-w-3xl text-lg text-slate-700">{t.about.intro}</p>
      </section>

      <Flow />

      <section>
        <h2 className="mb-4 text-xl font-semibold">{t.about.principlesTitle}</h2>
        <ul className="grid gap-4 sm:grid-cols-2">
          {t.about.principles.map((p, i) => (
            <li key={p.title}>
              <Reveal delay={i * 80} className="h-full rounded-2xl border border-brand/20 bg-brand-soft p-6">
                <h3 className="text-lg font-semibold text-brand">{p.title}</h3>
                <p className="mt-2 text-slate-800">{p.text}</p>
              </Reveal>
            </li>
          ))}
        </ul>
      </section>

      <p className="text-sm text-slate-600">{t.about.legal}</p>
    </div>
  )
}
