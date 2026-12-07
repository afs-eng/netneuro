import Link from 'next/link'
import { AccountAccess } from '@/components/account-access'
import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'

export default function ProfessionalWorkspacePage() {
  return (
    <><SiteHeader /><main id="main-content" tabIndex={-1} className="mx-auto min-h-[70vh] max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><p className="eyebrow">Espaço profissional</p><h1 className="mt-2 text-2xl font-semibold tracking-tight">Área da psicóloga</h1></div>
        <Link href="/" className="inline-flex min-h-11 items-center text-sm font-medium text-primary underline underline-offset-4">Voltar ao site público</Link>
      </div>
      <p className="mt-4 text-xs text-muted-foreground">Ambiente em desenvolvimento. Use dados fictícios. A disponibilidade já pode ser configurada; reservas, atendimento e pagamentos ainda não estão integrados.</p>
      <AccountAccess audience="professional" />
    </main><SiteFooter /></>
  )
}
