import Link from 'next/link'
import { notFound } from 'next/navigation'
import { SiteHeader } from '@/components/site-header'
import { Button } from '@/components/ui/button'
import { getProfessional } from '@/lib/public-professionals'
import { ReloadButton } from '@/components/reload-button'
import { PublicAvailability } from '@/components/public-availability'

export default async function ProfessionalPage({ params, searchParams }: {
  params: Promise<{ id: string }>
  searchParams: Promise<{ start?: string | string[] }>
}) {
  const { id } = await params
  const query = await searchParams
  const professional = await getProfessional(id)
  if (professional === 'not-found') notFound()
  return <>
    <SiteHeader />
    <main className="mx-auto max-w-3xl px-6 py-12">
      <Link href="/#psicologas" className="inline-flex min-h-11 items-center text-sm underline">Voltar às psicólogas</Link>
      {professional === null ? <section role="status" className="mt-6">
        <h1 className="text-3xl font-semibold">Não foi possível carregar este perfil.</h1>
        <p className="!text-foreground">Tente novamente em instantes.</p>
        <ReloadButton />
      </section> : <>
        <h1 className="mt-6 break-words text-4xl font-semibold tracking-tight">{professional.display_name}</h1>
        <p className="!text-foreground">CRP {professional.crp}</p>
        <dl className="my-8 grid gap-6 border-y border-border py-6 sm:grid-cols-2">
          <div><dt className="text-sm">Especialidade</dt><dd className="mt-2 break-words font-semibold">{professional.specialty}</dd></div>
          <div><dt className="text-sm">Abordagem</dt><dd className="mt-2 break-words font-semibold">{professional.approach}</dd></div>
        </dl>
        <h2 className="!text-2xl">Conheça a profissional</h2>
        <p className="whitespace-pre-wrap break-words !text-foreground">{professional.bio || 'A profissional ainda não adicionou uma apresentação.'}</p>
        <PublicAvailability professionalId={professional.id} start={typeof query.start === 'string' ? query.start : undefined} />
        <aside className="mt-10 rounded-xl bg-secondary p-6">
          <h2 className="!text-xl">Sobre a consulta</h2>
          <p className="!text-foreground">Valor previsto: R$ 100. Agendamento, pagamento e videochamada ainda não estão disponíveis.</p>
          <Button asChild className="min-h-11"><Link href="/conta">Acessar minha conta de paciente</Link></Button>
          <p className="mt-4 text-sm !text-foreground">Este acesso não reserva horário nem inicia cobrança.</p>
        </aside>
      </>}
    </main>
  </>
}
