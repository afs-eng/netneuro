import Link from 'next/link'
import { MobileNavigation } from '@/components/mobile-navigation'

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-30 border-b border-border bg-white/95 backdrop-blur-xl">
      <a href="#main-content" className="skip-link">Pular para o conteúdo</a>
      <div className="site-wrap flex min-h-19 items-center justify-between gap-4">
        <Link href="/" className="flex min-h-11 shrink-0 items-center gap-2 text-[29px] font-extrabold tracking-[-1.4px] text-primary" aria-label="NetNeuro, início">
          <span className="brand-mark" aria-hidden="true">n</span>
          <span>netneuro<span className="ml-1 text-[#9372ce]">.</span></span>
        </Link>
        <nav aria-label="Navegação principal" className="hidden items-center gap-6 text-sm font-semibold lg:flex">
          <Link className="inline-flex min-h-11 items-center hover:text-primary" href="/psicologas">Encontrar psicóloga</Link>
          <Link className="inline-flex min-h-11 items-center hover:text-primary" href="/#como">Como funciona</Link>
          <Link className="inline-flex min-h-11 items-center hover:text-primary" href="/#duvidas">Dúvidas</Link>
        </nav>
        <nav aria-label="Acesso às contas" className="ml-auto hidden items-center gap-6 text-sm font-bold text-primary lg:flex">
          <Link className="inline-flex min-h-11 items-center hover:underline" href="/conta">Área do paciente</Link>
          <Link className="inline-flex min-h-12 items-center rounded-lg border border-primary/35 px-5 transition-colors hover:bg-secondary" href="/profissional">Sou psicóloga</Link>
        </nav>
        <MobileNavigation />
      </div>
    </header>
  )
}
