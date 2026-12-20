import Link from 'next/link'
import { notFound } from 'next/navigation'
import { SiteHeader } from '@/components/site-header'
import { Button } from '@/components/ui/button'
import { getProfessional } from '@/lib/public-professionals'
import { ReloadButton } from '@/components/reload-button'
import { PublicAvailability } from '@/components/public-availability'
import { SiteFooter } from '@/components/site-footer'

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
    <main id="main-content" tabIndex={-1} className="bg-[#f5f3f8] pb-24 lg:pb-12"><div className="site-wrap py-6 sm:py-10">
      <Link href="/psicologas#psicologas" className="inline-flex min-h-11 items-center text-sm font-medium text-primary">← Voltar às psicólogas</Link>
      {professional === null ? <section role="status" className="mt-6">
        <h1 className="text-3xl font-semibold">Não foi possível carregar este perfil.</h1>
        <p className="!text-foreground">Tente novamente em instantes.</p>
        <ReloadButton />
      </section> : <>
        <div className="surface mt-5 flex items-center gap-5 p-6 sm:p-8">
          <span aria-hidden="true" className="grid size-20 shrink-0 place-items-center rounded-full bg-secondary text-3xl font-medium uppercase text-primary sm:size-28">{professional.display_name.slice(0, 1)}</span>
          <div className="min-w-0"><p className="eyebrow">Perfil profissional</p><h1 className="mt-2 break-words text-3xl font-semibold tracking-tight sm:text-4xl">{professional.display_name}</h1><p className="mt-3 text-sm text-muted-foreground">CRP {professional.crp}</p></div>
        </div>
        <nav aria-label="Seções do perfil" className="my-5 flex flex-wrap gap-5 border-b border-border text-sm font-semibold text-primary"><a href="#sobre" className="inline-flex min-h-12 items-center">Sobre a profissional</a><a href="#especialidades" className="inline-flex min-h-12 items-center">Especialidade e abordagem</a><a href="#agenda" className="inline-flex min-h-12 items-center">Ver agenda</a></nav>
        <div className="grid items-start gap-6 lg:grid-cols-[1.15fr_1fr]">
          <div className="min-w-0">
            <section id="sobre" className="surface p-6 sm:p-8" aria-labelledby="about-title">
              <h2 id="about-title" className="text-xl font-semibold tracking-tight">Conheça a profissional</h2>
              <p className="mt-5 whitespace-pre-wrap break-words leading-relaxed text-muted-foreground">{professional.bio || 'A profissional ainda não adicionou uma apresentação.'}</p>
            </section>
            <section id="especialidades" className="surface mt-5 p-6 sm:p-8"><h2 className="text-xl font-semibold">Especialidade e abordagem</h2><dl className="mt-6 grid gap-6 sm:grid-cols-2">
              <div><dt className="text-sm text-muted-foreground">Especialidade</dt><dd className="mt-2 break-words font-semibold">{professional.specialty}</dd></div>
              <div><dt className="text-sm text-muted-foreground">Abordagem</dt><dd className="mt-2 break-words font-semibold">{professional.approach}</dd></div>
            </dl></section>
            <aside className="mt-5 rounded-2xl bg-secondary p-6">
              <h2 className="text-xl font-semibold">Sobre a consulta</h2>
              <p className="my-4 text-sm">Valor por consulta no teste: <strong className="tabular-nums">R$ 100</strong>. Nos ambientes de teste habilitados, pacientes adultos com cadastro completo podem reservar um horário pela agenda e testar o pagamento pelo PayPal Sandbox, sem dinheiro real. Use apenas dados fictícios. A videochamada interna ainda não está integrada.</p>
              <Button asChild className="h-auto min-h-11 whitespace-normal"><Link href={`/conta/acompanhamentos?profissional=${professional.id}`}>Solicitar acompanhamento</Link></Button>
              <p className="mt-4 text-sm !text-foreground">Este acesso não reserva horário nem inicia cobrança.</p>
            </aside>
          </div>
          <div className="min-w-0 lg:sticky lg:top-24"><PublicAvailability professionalId={professional.id} professionalName={professional.display_name} start={typeof query.start === 'string' ? query.start : undefined} /></div>
        </div>
        <div className="fixed inset-x-0 bottom-0 z-20 flex items-center justify-between gap-3 border-t border-border bg-white px-4 py-3 pb-[max(.75rem,env(safe-area-inset-bottom))] shadow-lg lg:hidden"><div><p className="font-bold">R$ 100 <span className="text-xs font-normal text-muted-foreground">/ consulta</span></p><p className="text-xs text-muted-foreground">Teste sem dinheiro real</p></div><Button asChild><a href="#agenda">Ver agenda</a></Button></div>
      </>}
    </div></main>
    <SiteFooter />
  </>
}
