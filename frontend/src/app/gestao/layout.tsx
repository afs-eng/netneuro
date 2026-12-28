import type { ReactNode } from 'react'
import Link from 'next/link'

export default function ManagementLayout({ children }: { children: ReactNode }) {
  return <div className="min-h-screen bg-slate-50 text-foreground">
    <a className="skip-link" href="#main-content">Pular para o conteúdo</a>
    <header className="border-b border-border bg-white">
      <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-3 px-5 py-4">
        <span className="brand-mark" aria-hidden="true">n</span>
        <span className="text-xl font-bold tracking-tight text-primary">netneuro.</span>
        <span className="border-l border-border pl-3 text-sm font-medium">Gestão</span>
        <span className="ml-auto text-xs text-muted-foreground">Ambiente de testes</span>
        <nav aria-label="Seções da gestão" className="flex w-full flex-wrap gap-4 text-sm font-medium">
          <Link className="inline-flex min-h-11 items-center underline underline-offset-4" href="/gestao/financeiro">Financeiro</Link>
          <Link className="inline-flex min-h-11 items-center underline underline-offset-4" href="/gestao">Revisão profissional</Link>
          <Link className="inline-flex min-h-11 items-center underline underline-offset-4" href="/gestao/emails">Monitor de e-mails</Link>
          <Link className="inline-flex min-h-11 items-center underline underline-offset-4" href="/gestao/consultas">Consultas pendentes</Link>
        </nav>
      </div>
    </header>
    <main id="main-content" tabIndex={-1} className="mx-auto max-w-5xl px-5 py-7 sm:py-10">
      {children}
    </main>
  </div>
}
