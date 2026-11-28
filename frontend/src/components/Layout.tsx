import type { ReactNode } from 'react'
import { NavLink } from 'react-router'
import { LANG_LABELS, LANGS } from '../i18n'
import { useLang } from '../lang'

type NavKey = 'check' | 'specialist' | 'errors' | 'about'

const NAV: { key: NavKey; to: string; icon: ReactNode }[] = [
  {
    key: 'check',
    to: '/',
    icon: <path d="M9 12l2 2 4-4M12 3l7 4v5c0 4.5-3 8-7 9-4-1-7-4.5-7-9V7l7-4z" />,
  },
  {
    key: 'specialist',
    to: '/specialist',
    icon: <path d="M4 6h16M4 12h16M4 18h10" />,
  },
  {
    key: 'errors',
    to: '/errors',
    icon: <path d="M5 20V10M12 20V4M19 20v-7" />,
  },
  {
    key: 'about',
    to: '/about',
    icon: <path d="M12 8h.01M11 12h1v5h1M12 21a9 9 0 100-18 9 9 0 000 18z" />,
  },
]

function Icon({ children }: { children: ReactNode }) {
  return (
    <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      {children}
    </svg>
  )
}

export function LangSwitch() {
  const { lang, setLang, t } = useLang()
  return (
    <div role="group" aria-label={t.langSwitch} className="inline-flex rounded-xl border border-slate-300 bg-white p-1">
      {LANGS.map((l) => (
        <button
          key={l}
          type="button"
          onClick={() => setLang(l)}
          aria-pressed={lang === l}
          className={`min-h-10 min-w-11 rounded-lg px-3 text-sm font-semibold transition ${
            lang === l ? 'bg-brand text-white' : 'text-slate-700 hover:bg-slate-100'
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
    <div className="min-h-dvh pb-24 md:pb-0">
      <header className="sticky top-0 z-20 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <NavLink to="/" className="flex items-center gap-2">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-brand text-lg font-bold text-white" aria-hidden>
              A
            </span>
            <span className="leading-tight">
              <span className="block text-lg font-bold text-brand">{t.appName}</span>
              <span className="hidden text-xs text-slate-600 sm:block">{t.tagline}</span>
            </span>
          </NavLink>
          <nav className="hidden items-center gap-1 md:flex" aria-label="main">
            {NAV.map((n) => (
              <NavLink
                key={n.key}
                to={n.to}
                end={n.to === '/'}
                className={({ isActive }) =>
                  `rounded-xl px-4 py-2 font-medium transition ${isActive ? 'bg-brand-soft text-brand' : 'text-slate-700 hover:bg-slate-100'}`
                }
              >
                {t.nav[n.key]}
              </NavLink>
            ))}
          </nav>
          <LangSwitch />
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6 sm:py-10">{children}</main>

      <nav
        className="fixed inset-x-0 bottom-0 z-20 border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)] md:hidden"
        aria-label="main mobile"
      >
        <ul className="grid grid-cols-4">
          {NAV.map((n) => (
            <li key={n.key}>
              <NavLink
                to={n.to}
                end={n.to === '/'}
                className={({ isActive }) =>
                  `flex min-h-16 flex-col items-center justify-center gap-1 px-1 text-xs font-medium ${isActive ? 'text-brand' : 'text-slate-600'}`
                }
              >
                <Icon>{n.icon}</Icon>
                <span className="text-center leading-tight">{t.nav[n.key]}</span>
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
