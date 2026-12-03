import Link from 'next/link'
import { ArrowRight, Check, HeartHandshake } from 'lucide-react'
import { SiteHeader } from '@/components/site-header'
import { Button } from '@/components/ui/button'
import { listProfessionals } from '@/lib/public-professionals'
import { ReloadButton } from '@/components/reload-button'

export default async function HomePage({ searchParams }: {
  searchParams: Promise<Record<string, string | string[] | undefined>>
}) {
  const params = await searchParams
  const search = typeof params.search === 'string' ? params.search.slice(0, 200) : ''
  const specialty = typeof params.specialty === 'string' ? params.specialty.slice(0, 120) : ''
  const page = typeof params.page === 'string' && /^[1-9]\d{0,4}$/.test(params.page) ? Number(params.page) : 1
  const query = new URLSearchParams({ search, specialty, page: String(page) })
  const catalog = await listProfessionals(query)
  function pageLink(number: number) {
    return `/?${new URLSearchParams({ search, specialty, page: String(number) })}#psicologas`
  }

  return (
    <>
      <SiteHeader />
      <main>
        <section className="mx-auto grid max-w-6xl gap-10 px-6 py-14 sm:py-20 md:grid-cols-[1.5fr_1fr] md:items-center" aria-labelledby="welcome-title">
          <div>
            <span className="text-sm font-semibold uppercase tracking-widest text-primary">Psicologia online</span>
            <h1 id="welcome-title" className="mt-4 max-w-2xl text-4xl font-semibold leading-tight tracking-tight sm:text-5xl">Um espaço de escuta.<br />Uma escolha sua.</h1>
            <p className="mt-5 max-w-xl text-lg !text-foreground">Conheça as psicólogas da NetNeuro, suas especialidades e abordagens. Encontre uma profissional com quem você se identifique.</p>
            <Button asChild size="lg"><Link href="#psicologas">Encontrar minha psicóloga <ArrowRight aria-hidden="true" /></Link></Button>
          </div>
          <aside className="rounded-2xl bg-secondary p-7 sm:p-9" aria-label="Sobre o atendimento">
            <HeartHandshake className="mb-5 size-9 text-primary" aria-hidden="true" />
            <h2 className="!text-2xl !tracking-tight">Cuidado com transparência</h2>
            <ul className="space-y-4 text-sm leading-relaxed">
              <li className="flex gap-3"><Check className="size-5 shrink-0 text-primary" aria-hidden="true" />Perfis publicados após revisão administrativa.</li>
              <li className="flex gap-3"><Check className="size-5 shrink-0 text-primary" aria-hidden="true" />Especialidade e abordagem para orientar sua escolha.</li>
            </ul>
            <p className="mt-6 text-sm !text-foreground">Consulta prevista: <strong>R$ 100</strong>. Agendamento, pagamento e videochamada ainda estão em implantação.</p>
          </aside>
        </section>

        <section id="psicologas" className="scroll-mt-6 border-y border-border bg-white" aria-labelledby="catalog-title">
          <div className="mx-auto max-w-6xl px-6 py-12">
            <h2 id="catalog-title" className="!text-3xl !tracking-tight">Encontre sua psicóloga</h2>
            <p className="!text-foreground">Explore os perfis aprovados. Você não precisa criar uma conta para conhecê-los.</p>
            <form key={`${search}:${specialty}`} action="/#psicologas" method="get" className="my-8 grid gap-4 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
              <label htmlFor="search" className="text-sm font-medium">Nome ou abordagem
                <input id="search" name="search" type="search" maxLength={200} defaultValue={search} placeholder="O que você procura?" className="mt-2 block min-h-11 w-full" />
              </label>
              <label htmlFor="specialty" className="text-sm font-medium">Especialidade
                <input id="specialty" name="specialty" maxLength={120} defaultValue={specialty} placeholder="Ex.: Ansiedade" className="mt-2 block min-h-11 w-full" />
              </label>
              <Button type="submit" className="min-h-11">Buscar psicólogas</Button>
            </form>
            {(search || specialty || page > 1) && <Link href="/#psicologas" className="mb-6 inline-flex min-h-11 items-center text-sm font-semibold underline">Limpar filtros e paginação</Link>}
            {catalog === null ? (
              <div role="status" className="rounded-lg border border-border p-6">
                <h3>Não foi possível carregar o catálogo.</h3>
                <p className="!text-foreground">O serviço pode estar indisponível ou a página solicitada não existe. Nenhum perfil demonstrativo foi usado como substituto.</p>
                <ReloadButton />
              </div>
            ) : catalog.results.length === 0 ? (
              <div className="rounded-lg bg-secondary p-6" role="status">
                <h3>{search || specialty ? 'Nenhuma profissional encontrada com esses filtros.' : 'Ainda não há psicólogas publicadas.'}</h3>
                <p className="!text-foreground">Os perfis aparecem aqui após aprovação administrativa. Cadastro e login não publicam um perfil automaticamente.</p>
                <Link href="/#psicologas" className="inline-flex min-h-11 items-center font-semibold underline">Ver catálogo sem filtros</Link>
              </div>
            ) : (
              <>
                <p className="text-sm !text-foreground">{catalog.count} {catalog.count === 1 ? 'profissional encontrada' : 'profissionais encontradas'}</p>
                <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
                  {catalog.results.map(professional => (
                    <article key={professional.id} className="flex flex-col rounded-xl border border-border p-6">
                      <span className="mb-5 grid size-12 place-items-center rounded-full bg-secondary text-xl font-semibold text-primary" aria-hidden="true">{professional.display_name.slice(0, 1)}</span>
                      <h3 className="!text-xl break-words">{professional.display_name}</h3>
                      <p className="text-sm !text-foreground">CRP {professional.crp}</p>
                      <p className="!text-foreground"><strong>{professional.specialty}</strong><br />{professional.approach}</p>
                      <p className="mb-6 line-clamp-3 break-words text-sm !text-foreground">{professional.bio || 'Conheça a especialidade e a abordagem desta profissional.'}</p>
                      <Button asChild variant="outline" className="mt-auto min-h-11"><Link href={`/psicologas/${professional.id}`}>Conhecer psicóloga<span className="sr-only">: {professional.display_name}</span></Link></Button>
                    </article>
                  ))}
                </div>
                <nav aria-label="Paginação de psicólogas" className="mt-8 flex flex-wrap items-center !gap-6 text-sm">
                  {catalog.previous && page > 1 && <Link className="inline-flex min-h-11 items-center underline" href={pageLink(page - 1)}>Página anterior</Link>}
                  <span>Página {page}</span>
                  {catalog.next && <Link className="inline-flex min-h-11 items-center underline" href={pageLink(page + 1)}>Próxima página</Link>}
                </nav>
              </>
            )}
          </div>
        </section>
        <section className="mx-auto max-w-6xl px-6 py-12" aria-labelledby="steps-title">
          <h2 id="steps-title" className="!text-2xl">Uma escolha com informação</h2>
          <ol className="grid list-inside list-decimal gap-6 text-base leading-relaxed md:grid-cols-3">
            <li>Explore as especialidades.</li><li>Conheça o perfil da profissional.</li><li>Crie sua conta para a próxima etapa.</li>
          </ol>
          <p className="mt-6 text-sm !text-foreground">Criar conta ainda não reserva uma consulta. Plataforma em desenvolvimento: use apenas dados fictícios nos testes.</p>
        </section>
      </main>
      <footer className="border-t border-border px-6 py-6 text-center text-sm">
        NetNeuro · Psicologia online <span aria-hidden="true">|</span> <Link href="/profissional" className="inline-flex min-h-11 items-center underline">Acesso profissional</Link>
      </footer>
    </>
  )
}
