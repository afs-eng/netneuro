import Link from 'next/link'
import type { ReactNode } from 'react'

export function ProfessionalPortal({ children, nativeNavigation = false }: { children: ReactNode; nativeNavigation?: boolean }) {
  const NavigationLink = nativeNavigation ? 'a' : Link
  return <div className="flex min-h-screen flex-col bg-slate-50">
    <header className="border-b border-border bg-white">
      <a href="#main-content" className="skip-link">Pular para o conteúdo</a>
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-6 gap-y-1 px-4 py-3 sm:px-8">
        <NavigationLink href="/profissional" className="inline-flex min-h-11 items-center gap-3" aria-label="NetNeuro, portal profissional">
          <span className="brand-mark" aria-hidden="true">n</span>
          <span className="text-lg font-bold tracking-tight text-primary">netneuro.</span>
        </NavigationLink>
        <p className="text-sm font-semibold text-foreground">Portal profissional</p>
        <NavigationLink href="/" className="inline-flex min-h-11 items-center text-sm font-medium text-muted-foreground underline underline-offset-4">Ver site público</NavigationLink>
      </div>
    </header>
    <div className="flex-1">{children}</div>
    <footer className="border-t border-border bg-white">
      <p className="mx-auto max-w-7xl px-4 py-5 text-xs text-muted-foreground sm:px-8">NetNeuro · Ambiente de trabalho da psicóloga · Em desenvolvimento, somente dados fictícios.</p>
    </footer>
  </div>
}
