import Link from 'next/link'
import { AccountAccess } from '@/components/account-access'
import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'

export default function FamilyPage() {
  return <><SiteHeader /><main id="main-content" tabIndex={-1} className="mx-auto min-h-[70vh] max-w-3xl px-5 py-8 sm:px-8 sm:py-12">
    <Link href="/conta" className="inline-flex min-h-11 items-center text-sm font-medium underline underline-offset-4">Voltar à minha conta</Link>
    <p className="eyebrow mt-7">Seu espaço de cuidado</p>
    <h1 className="mt-3 text-3xl font-semibold tracking-tight">Menores sob minha responsabilidade</h1>
    <p className="mt-3 !text-foreground">Cadastre e acompanhe vínculos pendentes. O cadastro não libera atendimento nem acesso clínico.</p>
    <p className="development-note mt-5">Durante os testes, use apenas dados fictícios. Não informe dados clínicos ou documentos reais.</p>
    <AccountAccess patientSection="family" />
  </main><SiteFooter /></>
}
