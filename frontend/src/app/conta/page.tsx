import Link from 'next/link'
import { AccountAccess } from '@/components/account-access'
import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'

export default function AccountPage() {
  return (
    <><SiteHeader /><main id="main-content" tabIndex={-1} className="mx-auto min-h-[70vh] max-w-lg px-5 py-8 sm:px-8 sm:py-12">
      <Link href="/" className="inline-flex min-h-11 items-center text-sm font-medium underline underline-offset-4">Voltar ao site</Link>
      <p className="eyebrow mt-7">Seu espaço de cuidado</p>
      <h1 className="mt-3 text-3xl font-semibold tracking-tight">Área do paciente e responsável</h1>
      <p className="mt-3 !text-foreground">Encontre uma psicóloga ou inicie o cadastro separado de um menor sob sua responsabilidade.</p>
      <p className="development-note mt-5">Durante os testes, use apenas dados fictícios. Não informe dados clínicos ou documentos reais.</p>
      <AccountAccess />
    </main><SiteFooter /></>
  )
}
