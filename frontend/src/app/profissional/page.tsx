import Link from 'next/link'
import { AccountAccess } from '@/components/account-access'

export default function ProfessionalWorkspacePage() {
  return (
    <main className="mx-auto max-w-2xl px-6 py-10 sm:py-16">
      <Link href="/" className="inline-flex min-h-11 items-center text-sm font-medium underline underline-offset-4">Voltar ao site público</Link>
      <p className="mt-8 text-sm font-semibold uppercase tracking-widest !text-primary">NetNeuro · Profissionais</p>
      <h1 className="text-3xl font-semibold tracking-tight">Área da psicóloga</h1>
      <p className="mt-3 !text-foreground">Acompanhe seu cadastro e a análise do seu perfil. Este é o espaço profissional, separado da área do paciente.</p>
      <p className="rounded-lg bg-secondary p-4 text-sm !text-foreground">Ambiente em desenvolvimento. Use dados fictícios: agenda, atendimento e pagamentos ainda não estão integrados.</p>
      <AccountAccess audience="professional" />
    </main>
  )
}
