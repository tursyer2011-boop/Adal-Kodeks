import { useLang } from '../lang'

export function About() {
  const { t } = useLang()
  return (
    <div className="space-y-10">
      <section className="space-y-3">
        <h1 className="text-3xl font-bold">{t.about.title}</h1>
        <p className="max-w-3xl text-lg text-slate-700">{t.about.intro}</p>
      </section>

      <section>
        <h2 className="mb-4 text-xl font-semibold">{t.about.stepsTitle}</h2>
        <ol className="grid gap-4 md:grid-cols-3">
          {t.about.steps.map((s, i) => (
            <li key={s.title} className="rounded-2xl border border-slate-200/80 bg-white shadow-sm p-6">
              <span className="grid h-10 w-10 place-items-center rounded-full bg-brand text-lg font-bold text-white" aria-hidden>
                {i + 1}
              </span>
              <h3 className="mt-4 text-lg font-semibold">{s.title}</h3>
              <p className="mt-2 text-slate-700">{s.text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section>
        <h2 className="mb-4 text-xl font-semibold">{t.about.principlesTitle}</h2>
        <ul className="grid gap-4 sm:grid-cols-2">
          {t.about.principles.map((p) => (
            <li key={p.title} className="rounded-2xl border border-brand/20 bg-brand-soft p-6">
              <h3 className="text-lg font-semibold text-brand">{p.title}</h3>
              <p className="mt-2 text-slate-800">{p.text}</p>
            </li>
          ))}
        </ul>
      </section>

      <p className="text-sm text-slate-600">{t.about.legal}</p>
    </div>
  )
}
