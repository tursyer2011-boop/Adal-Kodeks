// Логотип Adal Kodeks: раскрытая книга со щитом и галочкой (рисованный SVG).
export function Logo({ className = 'h-10 w-10', title }: { className?: string; title?: string }) {
  return (
    <svg viewBox="0 0 64 64" className={className} role={title ? 'img' : undefined} aria-hidden={title ? undefined : true}>
      {title && <title>{title}</title>}
      <rect x="2" y="2" width="60" height="60" rx="16" fill="#0f2442" />
      {/* страницы книги */}
      <path d="M10 20c7-3 15-3 22 1v28c-7-4-15-4-22-1z" fill="#fdf6e3" />
      <path d="M54 20c-7-3-15-3-22 1v28c7-4 15-4 22-1z" fill="#f5e7c4" />
      <path d="M32 21v28" stroke="#c7a25a" strokeWidth="1.5" />
      <path d="M14 26c5-1.5 10-1.3 14 .5M14 31c5-1.5 10-1.3 14 .5M36 26.5c4-1.8 9-2 14-.5M36 31.5c4-1.8 9-2 14-.5" stroke="#d8c08a" strokeWidth="1.4" fill="none" strokeLinecap="round" />
      {/* щит */}
      <path d="M32 12l11 4.5v9.5c0 8-4.8 13.6-11 15.8-6.2-2.2-11-7.8-11-15.8v-9.5z" fill="#f59e0b" stroke="#0f2442" strokeWidth="2" />
      <path d="M26.5 26.5l4 4 7.5-8" stroke="#0f2442" strokeWidth="3" fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}
