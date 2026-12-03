import Link from 'next/link'
import { Leaf } from 'lucide-react'

export function SiteHeader() {
  return (
    <header className="border-b border-border bg-background">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-5">
        <Link href="/" className="flex min-h-11 items-center gap-2 text-2xl font-semibold tracking-tight" aria-label="NetNeuro, início">
          <Leaf aria-hidden="true" className="text-primary" /> netneuro<span className="text-primary">.</span>
        </Link>
        <nav aria-label="Navegação principal" className="!flex-initial flex-wrap items-center !gap-4 text-sm sm:!gap-6">
          <Link className="inline-flex min-h-11 items-center hover:underline" href="/#psicologas">Encontrar psicóloga</Link>
          <Link className="inline-flex min-h-11 items-center hover:underline" href="/conta">Área do paciente</Link>
          <Link className="inline-flex min-h-11 items-center font-semibold text-primary hover:underline" href="/profissional">Sou psicóloga</Link>
        </nav>
      </div>
    </header>
  )
}
