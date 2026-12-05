import Link from 'next/link'
import Image from 'next/image'
import { ArrowRight, Check, Heart, HeartHandshake, MessageCircle, Sparkles, Clock3, Leaf, ChevronDown } from 'lucide-react'
import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'
import { Button } from '@/components/ui/button'
import { ProfessionalSearch } from '@/components/professional-search'
import { PublicDirectory } from '@/components/public-directory'
import { publicTopics } from '@/lib/public-topics'

const topicIcons = [HeartHandshake, MessageCircle, Heart, Sparkles, Leaf, Clock3]

export default async function HomePage({ searchParams }: {
  searchParams: Promise<Record<string, string | string[] | undefined>>
}) {
  const params = await searchParams
  // Preserva links antigos de busca sem misturar o catálogo com a apresentação.
  if (['search', 'specialty', 'page'].some(key => params[key] !== undefined)) {
    return <><SiteHeader /><main id="main-content" tabIndex={-1}><PublicDirectory params={params} path="/" /></main><SiteFooter /></>
  }
  return <>
    <SiteHeader />
    <main id="main-content" tabIndex={-1}>
      <section aria-labelledby="welcome-title" className="overflow-hidden bg-[#f5f0fa]">
        <div className="site-wrap grid items-center gap-8 py-10 md:min-h-[530px] md:grid-cols-[1.02fr_1fr] md:gap-14 md:py-12">
          <div>
            <p className="eyebrow">Psicologia online</p>
            <h1 id="welcome-title" className="my-6 text-[44px] font-extrabold leading-[1.06] tracking-[-2px] sm:text-6xl lg:text-[58px] lg:tracking-[-2.6px]">Viver bem começa<br />por <span className="text-primary">cuidar de si.</span></h1>
            <p className="max-w-lg text-base leading-relaxed text-muted-foreground sm:text-lg">Encontre uma psicóloga que entende o seu momento. Um espaço de escuta, acolhimento e cuidado, onde quer que você esteja.</p>
            <div className="mt-7 flex flex-wrap items-center gap-5"><Button asChild size="lg"><Link href="/psicologas">Encontrar minha psicóloga <ArrowRight aria-hidden="true" /></Link></Button><Link href="#como" className="inline-flex min-h-11 items-center text-sm font-bold text-primary">Como funciona</Link></div>
            <div className="mt-5 flex flex-wrap gap-x-5 gap-y-2 text-xs text-muted-foreground"><span className="flex items-center gap-2"><Check aria-hidden="true" className="size-4 text-primary" />Escolha com autonomia</span><span className="flex items-center gap-2"><Check aria-hidden="true" className="size-4 text-primary" />Perfis revisados pela administração</span></div>
          </div>
          <div className="relative mb-2 md:mb-0">
            <div className="hero-scene"><Image src="/images/cuidado-online.svg" alt="Ilustração de uma pessoa conversando pelo notebook em um ambiente acolhedor" width={640} height={520} preload className="h-auto w-full" /></div>
            <div className="absolute bottom-5 left-3 flex max-w-[calc(100%-24px)] items-center gap-3 rounded-xl bg-white p-4 shadow-lg md:-left-6 md:px-6"><span className="grid size-11 shrink-0 place-items-center rounded-full bg-secondary text-primary"><Heart aria-hidden="true" className="size-5" /></span><div><p className="text-sm font-bold">No seu tempo, do seu jeito.</p><p className="mt-1 text-xs text-muted-foreground">Cuidado que cabe na sua rotina.</p></div></div>
          </div>
        </div>
      </section>
      <section aria-label="Encontre sua especialista" className="border-b border-border py-6"><div className="site-wrap"><ProfessionalSearch search="" specialty="" /></div></section>
      <section className="site-wrap py-12 sm:py-16" aria-labelledby="topics-title">
        <h2 id="topics-title" className="section-title">O que você gostaria de cuidar hoje?</h2><p className="mb-7 mt-3 text-muted-foreground">Explore os temas e conheça profissionais que podem acompanhar você.</p>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">{publicTopics.map((topic, index) => {
          const Icon = topicIcons[index]
          return <Link key={topic} className="topic-link" href={`/psicologas?${new URLSearchParams({ specialty: topic })}#psicologas`}><Icon aria-hidden="true" className="size-7 text-primary" />{topic}</Link>
        })}</div>
      </section>
      <section id="como" aria-labelledby="steps-title" className="site-wrap grid items-center gap-8 py-10 md:grid-cols-[1fr_1.15fr] md:gap-16 md:py-14">
        <Image src="/images/escuta.svg" alt="Ilustração de um espaço de escuta com duas pessoas conversando" width={600} height={460} className="h-auto w-full rounded-2xl bg-[#f6e4d9]" />
        <div><p className="eyebrow">Simples e próximo</p><h2 id="steps-title" className="section-title mt-4">O primeiro passo pode ser mais simples do que você imagina.</h2><ol className="mt-7 space-y-6">
          {[
            ['Encontre sua psicóloga', 'Conheça perfis, abordagens e especialidades para escolher com tranquilidade.'],
            ['Consulte os horários', 'Veja as opções informadas na agenda e encontre o melhor momento para você.'],
            ['Prepare o próximo passo', 'Crie sua conta. A reserva e o atendimento online ainda estão em implantação.'],
          ].map(([title, description], index) => <li key={title} className="flex gap-4"><span aria-hidden="true" className="grid size-10 shrink-0 place-items-center rounded-full bg-secondary font-bold text-primary">{index + 1}</span><div><h3 className="text-lg font-bold">{title}</h3><p className="mt-1 text-sm text-muted-foreground">{description}</p></div></li>)}
        </ol></div>
      </section>
      <section aria-labelledby="join-title" className="site-wrap py-8"><div className="flex flex-col items-start justify-between gap-6 rounded-[18px] bg-[#ece5f8] p-7 sm:p-10 md:flex-row md:items-center"><div><h2 id="join-title" className="text-3xl font-bold tracking-tight">Você é psicóloga?</h2><p className="mt-3 text-muted-foreground">Conheça a proposta da NetNeuro e faça parte de uma rede de cuidado.</p></div><Button asChild size="lg"><Link href="/profissional">Conhecer a área profissional <ArrowRight aria-hidden="true" /></Link></Button></div></section>
      <section id="duvidas" aria-labelledby="faq-title" className="site-wrap py-12 sm:py-16"><div className="mx-auto max-w-3xl"><h2 id="faq-title" className="section-title mb-5">Perguntas frequentes</h2>
        {[
          ['Preciso criar conta para ver as psicólogas?', 'Não. Você pode explorar os perfis publicados e consultar os horários sem cadastro.'],
          ['Como os perfis são publicados?', 'A psicóloga faz o cadastro inicial. A administração revisa os dados e registra a conferência manual do CRP antes de aprovar a publicação. Não há consulta automática ao conselho.'],
          ['Já posso agendar e pagar uma consulta?', 'Ainda não. A agenda é informativa nesta etapa. Agendamento, pagamento e videochamada ainda não estão disponíveis.'],
        ].map(([question, answer]) => <details key={question} className="group border-b border-border"><summary className="flex min-h-16 list-none items-center justify-between gap-4 py-5 text-sm font-semibold [&::-webkit-details-marker]:hidden">{question}<ChevronDown aria-hidden="true" className="size-4 shrink-0 transition-transform group-open:rotate-180" /></summary><p className="pb-5 pr-6 text-sm text-muted-foreground">{answer}</p></details>)}
        <p className="development-note mt-7">Ambiente em desenvolvimento. Use apenas dados fictícios nos testes. Nenhuma reserva ou cobrança é realizada.</p>
      </div></section>
    </main>
    <SiteFooter />
  </>
}
