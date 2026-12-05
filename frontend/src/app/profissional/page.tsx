import Link from 'next/link'
import { AccountAccess } from '@/components/account-access'
import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'

export default function ProfessionalWorkspacePage() {
  return (
    <><SiteHeader /><main id="main-content" tabIndex={-1} className="mx-auto min-h-[70vh] max-w-4xl px-5 py-8 sm:px-8 sm:py-12">
      <Link href="/" className="inline-flex min-h-11 items-center text-sm font-medium underline underline-offset-4">Voltar ao site público</Link>
      <p className="eyebrow mt-7">NetNeuro · Profissionais</p>
      <h1 className="mt-3 text-3xl font-semibold tracking-tight">Área da psicóloga</h1>
      <p className="mt-3 !text-foreground">Acompanhe seu cadastro e a análise do seu perfil. Este é o espaço profissional, separado da área do paciente.</p>
      <p className="development-note mt-5">Ambiente em desenvolvimento. Use dados fictícios: agenda, atendimento e pagamentos ainda não estão integrados.</p>
      <AccountAccess audience="professional" />
    </main><SiteFooter /></>
  )
}
