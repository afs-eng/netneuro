import Link from 'next/link'
import { Clock3, Video, ArrowRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { listProfessionals } from '@/lib/public-professionals'
import { publicTopics } from '@/lib/public-topics'
import { ProfessionalSearch } from '@/components/professional-search'
import { PublicAvailability } from '@/components/public-availability'
import { ReloadButton } from '@/components/reload-button'

export async function PublicDirectory({ params, path = '/psicologas' }: {
  params: Record<string, string | string[] | undefined>; path?: string
}) {
  const search = typeof params.search === 'string' ? params.search.slice(0, 200) : ''
  const specialty = typeof params.specialty === 'string' ? params.specialty.slice(0, 120) : ''
  const page = typeof params.page === 'string' && /^[1-9]\d{0,4}$/.test(params.page) ? Number(params.page) : 1
  const catalog = await listProfessionals(new URLSearchParams({ search, specialty, page: String(page) }))
  const link = (topic: string, number = 1) => `${path}?${new URLSearchParams({ search, specialty: topic, page: String(number) })}#psicologas`
  return <section id="psicologas" aria-labelledby="catalog-title" className="bg-[#f5f3f8] py-6 sm:py-8">
    <div className="site-wrap">
      <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
        <div><p className="eyebrow">Encontre sua conexão</p><h1 id="catalog-title" className="section-title mt-3">Encontre sua psicóloga</h1><p className="mt-3 text-muted-foreground">Conheça as profissionais e consulte seus próximos horários.</p></div>
        {(search || specialty || page > 1) && <Link href={`${path}#psicologas`} className="inline-flex min-h-11 items-center text-sm font-semibold text-primary underline">Limpar filtros e paginação</Link>}
      </div>
      <div className="surface mb-5 p-4"><ProfessionalSearch search={search} specialty={specialty} action={`${path}#psicologas`} /></div>
      <nav aria-label="Filtrar por especialidade" className="mb-6 flex gap-2 overflow-x-auto pb-2 sm:flex-wrap">
        {['', ...publicTopics].map(topic => <Link key={topic} href={link(topic)} className="filter-pill shrink-0" aria-current={specialty === topic ? 'true' : undefined}>{topic || 'Todas'}</Link>)}
      </nav>
      {catalog === null ? <div role="status" className="surface p-7"><h2 className="text-xl font-semibold">Não foi possível carregar o catálogo.</h2><p className="my-3 text-muted-foreground">Tente novamente em instantes. Não usamos perfis fictícios como substituição.</p><ReloadButton /></div>
        : !catalog.results.length ? <div role="status" className="surface p-7"><h2 className="text-xl font-semibold">{search || specialty ? 'Nenhuma profissional encontrada com esses filtros.' : 'Ainda não há psicólogas publicadas.'}</h2><p className="my-3 text-muted-foreground">Os perfis aparecem após aprovação administrativa. Experimente consultar o catálogo sem filtros.</p><Link href={`${path}#psicologas`} className="inline-flex min-h-11 items-center font-semibold text-primary underline">Ver catálogo sem filtros</Link></div>
          : <>
            <p className="mb-5 text-sm tabular-nums text-muted-foreground">{catalog.count} {catalog.count === 1 ? 'profissional encontrada' : 'profissionais encontradas'}</p>
            <div className="grid gap-8">
              {catalog.results.map(professional => <article key={professional.id} aria-label={`Perfil de ${professional.display_name}`} className="grid items-start gap-4 lg:grid-cols-[1.15fr_1fr] lg:gap-5">
                <div className="surface flex h-full flex-col p-5 sm:p-7">
                  <div className="flex items-start gap-4 sm:gap-5">
                    <div className="shrink-0"><span aria-hidden="true" className="grid size-20 place-items-center rounded-full bg-secondary text-3xl font-semibold uppercase text-primary sm:size-24">{professional.display_name.slice(0, 1)}</span><p className="mt-3 max-w-24 break-words text-xs text-muted-foreground">CRP {professional.crp}</p></div>
                    <div className="min-w-0"><p className="mb-2 inline-block rounded-md bg-secondary px-2 py-1 text-xs font-medium text-primary">Perfil profissional</p><h2 className="break-words text-xl font-bold tracking-tight sm:text-2xl">{professional.display_name}</h2><p className="mt-2 break-words text-sm text-muted-foreground">{professional.approach}</p><span className="mt-3 inline-block max-w-full break-words rounded-md bg-secondary px-2 py-1 text-xs text-primary">{professional.specialty}</span></div>
                  </div>
                  <p className="mb-4 mt-6 flex items-center gap-2 border-b border-border pb-3 text-sm font-bold text-primary"><Video aria-hidden="true" className="size-4" />Atendimento online</p>
                  <div className="flex flex-wrap items-center justify-between gap-3"><p className="flex items-center gap-2 text-sm"><Clock3 aria-hidden="true" className="size-4" />Consulta de psicologia</p><p className="text-xl font-bold tabular-nums">R$ 100</p></div>
                  <p className="mt-2 text-xs text-muted-foreground">Valor por consulta no teste · PayPal Sandbox, sem dinheiro real</p>
                  <p className="mb-6 mt-5 line-clamp-4 break-words text-sm leading-relaxed text-muted-foreground">{professional.bio || 'Conheça a especialidade e a abordagem desta profissional.'}</p>
                  <Button asChild variant="link" className="mt-auto self-start px-0"><Link href={`/psicologas/${professional.id}`}>Ver perfil e horários <ArrowRight aria-hidden="true" /><span className="sr-only">: {professional.display_name}</span></Link></Button>
                </div>
                <PublicAvailability professionalId={professional.id} professionalName={professional.display_name} compact />
              </article>)}
            </div>
            <nav aria-label="Paginação de psicólogas" className="mt-8 flex flex-wrap items-center gap-6 text-sm">
              {catalog.previous && page > 1 && <Link className="inline-flex min-h-11 items-center font-semibold text-primary underline" href={link(specialty, page - 1)}>Página anterior</Link>}
              <span>Página {page}</span>
              {catalog.next && <Link className="inline-flex min-h-11 items-center font-semibold text-primary underline" href={link(specialty, page + 1)}>Próxima página</Link>}
            </nav>
          </>}
      <p className="mt-7 text-xs text-muted-foreground">Nos ambientes de teste habilitados, pacientes adultos com cadastro completo podem reservar horários e testar o pagamento pelo PayPal Sandbox, sem dinheiro real. Use apenas dados fictícios. A disponibilidade é conferida ao reservar; consultar a agenda não garante o horário. A videochamada interna ainda não está integrada.</p>
    </div>
  </section>
}
