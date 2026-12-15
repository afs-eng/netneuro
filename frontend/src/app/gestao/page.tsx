import { ReviewWorkspace } from '@/components/review-workspace'

export const metadata = { title: 'Gestão | NetNeuro' }

export default function ManagementPage() {
  return <div className="min-h-screen bg-slate-50 text-foreground">
    <a className="skip-link" href="#main-content">Pular para o conteúdo</a>
    <header className="border-b border-border bg-white">
      <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-3 px-5 py-4">
        <span className="brand-mark" aria-hidden="true">n</span>
        <span className="text-xl font-bold tracking-tight text-primary">netneuro.</span>
        <span className="border-l border-border pl-3 text-sm font-medium">Gestão</span>
        <span className="ml-auto text-xs text-muted-foreground">Ambiente de testes</span>
      </div>
    </header>
    <main id="main-content" tabIndex={-1} className="mx-auto max-w-5xl px-5 py-7 sm:py-10">
      <ReviewWorkspace />
    </main>
  </div>
}
