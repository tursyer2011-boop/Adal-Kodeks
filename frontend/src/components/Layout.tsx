import { BarChart3, Building2, Info, MessagesSquare, ShieldCheck, Table2, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { NavLink } from 'react-router'
import { LANG_LABELS, LANGS } from '../i18n'
import { useLang } from '../lang'
import { Logo } from './Logo'

type NavKey = 'check' | 'specialist' | 'errors' | 'chat' | 'catalog' | 'about'

const NAV: { key: NavKey; to: string; icon: LucideIcon }[] = [
  { key: 'check', to: '/', icon: ShieldCheck },
  { key: 'chat', to: '/chat', icon: MessagesSquare },
  { key: 'catalog', to: '/catalog', icon: Building2 },
  { key: 'specialist', to: '/specialist', icon: Table2 },
  { key: 'errors', to: '/errors', icon: BarChart3 },
  { key: 'about', to: '/about', icon: Info },
]

export function LangSwitch() {
  const { lang, setLang, t } = useLang()
  return (
    <div role="group" aria-label={t.langSwitch} className="inline-flex rounded-xl border border-white/25 bg-white/10 p-1 backdrop-blur">
      {LANGS.map((l) => (
        <button
          key={l}
          type="button"
          onClick={() => setLang(l)}
          aria-pressed={lang === l}
          className={`min-h-10 min-w-11 rounded-lg px-3 text-sm font-semibold transition ${
            lang === l ? 'bg-amber-400 text-navy' : 'text-white/90 hover:bg-white/15'
          }`}
        >
          {LANG_LABELS[l]}
        </button>
      ))}
    </div>
  )
}

export function Layout({ children }: { children: ReactNode }) {
  const { t } = useLang()
  return (
    <div className="flex min-h-dvh flex-col pb-24 md:pb-0">
      <header className="site-header sticky top-0 z-20 text-white shadow-lg shadow-navy/20">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <NavLink to="/" className="flex items-center gap-3">
            <Logo className="h-11 w-11 drop-shadow" title={t.logoAlt} />
            <span className="leading-tight">
              <span className="block text-lg font-bold tracking-tight">{t.appName}</span>
              <span className="hidden text-xs text-white/75 sm:block">{t.tagline}</span>
            </span>
          </NavLink>
          <nav className="hidden items-center gap-1 md:flex" aria-label="main">
            {NAV.map((n) => (
              <NavLink
                key={n.key}
                to={n.to}
                end={n.to === '/'}
                className={({ isActive }) =>
                  `inline-flex items-center gap-2 whitespace-nowrap rounded-xl px-3 py-2 font-medium transition ${
                    isActive ? 'bg-white text-navy shadow' : 'text-white/90 hover:bg-white/15'
                  }`
                }
              >
                <n.icon className="h-4 w-4" aria-hidden />
                {n.key === 'catalog' ? t.navCatalog : t.nav[n.key]}
              </NavLink>
            ))}
          </nav>
          <LangSwitch />
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6 sm:py-10">{children}</main>

      <footer className="border-t border-slate-200 bg-white/70">
        <div className="mx-auto max-w-6xl space-y-1 px-4 py-5 text-xs text-slate-600 sm:px-6">
          <p>{t.aiDisclaimer}</p>
          {t.photoCredit && (
            <p>
              📷{' '}
              {t.photoCredit.split(/(https?:\/\/\S+)/).map((part, i) =>
                /^https?:\/\//.test(part) ? (
                  <a key={i} href={part} target="_blank" rel="noreferrer" className="underline underline-offset-2">
                    {part}
                  </a>
                ) : (
                  part
                ),
              )}
            </p>
          )}
        </div>
      </footer>

      <nav
        className="fixed inset-x-0 bottom-0 z-20 border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)] md:hidden"
        aria-label="main mobile"
      >
        <ul className="grid grid-cols-6">
          {NAV.map((n) => (
            <li key={n.key}>
              <NavLink
                to={n.to}
                end={n.to === '/'}
                className={({ isActive }) =>
                  `flex min-h-16 flex-col items-center justify-center gap-1 px-1 text-[11px] font-medium ${isActive ? 'text-brand' : 'text-slate-500'}`
                }
              >
                <n.icon className="h-6 w-6" aria-hidden />
                <span className="text-center leading-tight">{n.key === 'catalog' ? t.navCatalog : t.nav[n.key]}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
    </div>
  )
}

export function DemoBadge() {
  const { t } = useLang()
  return (
    <span className="inline-flex items-center rounded-full border border-dashed border-slate-400 bg-white px-3 py-1 text-xs font-semibold uppercase tracking-wide text-slate-600">
      {t.demoBadge}
    </span>
  )
}
