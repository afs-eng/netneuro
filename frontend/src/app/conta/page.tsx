import Link from 'next/link'
import { AccountAccess } from '@/components/account-access'

export default function AccountPage() {
  return (
    <main className="mx-auto max-w-xl px-6 py-10 sm:py-16">
      <Link href="/" className="inline-flex min-h-11 items-center text-sm font-medium underline underline-offset-4">Voltar ao site</Link>
      <h1 className="mt-8 text-3xl font-semibold tracking-tight">Área do paciente</h1>
      <p className="mt-3 !text-foreground">Seu acesso para encontrar uma psicóloga e, nas próximas etapas, acompanhar suas consultas.</p>
      <p className="rounded-lg bg-secondary p-4 text-sm !text-foreground">Durante os testes, use apenas dados fictícios. Não informe dados clínicos ou documentos reais.</p>
      <AccountAccess />
    </main>
  )
}
