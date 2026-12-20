import Link from 'next/link'
import Image from 'next/image'
import { ArrowRight, Heart, HeartHandshake, MessageCircle, Sparkles, Clock3, Leaf, ChevronDown } from 'lucide-react'
import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'
import { Button } from '@/components/ui/button'
import { PublicDirectory } from '@/components/public-directory'
import { publicTopics } from '@/lib/public-topics'

const topicIcons = [HeartHandshake, MessageCircle, Heart, Sparkles, Leaf, Clock3]

export default async function HomePage({ searchParams }: {
  searchParams: Promise<Record<string, string | string[] | undefined>>
}) {
  const params = await searchParams
  return <>
    <SiteHeader />
    <main id="main-content" tabIndex={-1}>
      <PublicDirectory params={params} path="/" />
      <section className="site-wrap py-12 sm:py-16" aria-labelledby="topics-title">
        <h2 id="topics-title" className="section-title">O que você gostaria de cuidar hoje?</h2><p className="mb-7 mt-3 text-muted-foreground">Explore os temas e conheça profissionais que podem acompanhar você.</p>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">{publicTopics.map((topic, index) => {
          const Icon = topicIcons[index]
          return <Link key={topic} className="topic-link" href={`/?${new URLSearchParams({ specialty: topic })}#psicologas`}><Icon aria-hidden="true" className="size-7 text-primary" />{topic}</Link>
        })}</div>
      </section>
      <section id="como" aria-labelledby="steps-title" className="site-wrap grid items-center gap-8 py-10 md:grid-cols-[1fr_1.15fr] md:gap-16 md:py-14">
        <Image src="/images/escuta.svg" alt="Ilustração de um espaço de escuta com duas pessoas conversando" width={600} height={460} className="h-auto w-full rounded-2xl bg-[#f6e4d9]" />
        <div><p className="eyebrow">Simples e próximo</p><h2 id="steps-title" className="section-title mt-4">O primeiro passo pode ser mais simples do que você imagina.</h2><ol className="mt-7 space-y-6">
          {[
            ['Encontre sua psicóloga', 'Conheça perfis, abordagens e especialidades para escolher com tranquilidade.'],
            ['Consulte os horários', 'Veja as opções informadas na agenda e encontre o melhor momento para você.'],
            ['Teste o agendamento', 'Nos ambientes de teste habilitados, crie seu cadastro adulto, escolha um horário e teste o pagamento pelo PayPal Sandbox. Use apenas dados fictícios, sem dinheiro real.'],
          ].map(([title, description], index) => <li key={title} className="flex gap-4"><span aria-hidden="true" className="grid size-10 shrink-0 place-items-center rounded-full bg-secondary font-bold text-primary">{index + 1}</span><div><h3 className="text-lg font-bold">{title}</h3><p className="mt-1 text-sm text-muted-foreground">{description}</p></div></li>)}
        </ol></div>
      </section>
      <section aria-labelledby="join-title" className="site-wrap py-8"><div className="flex flex-col items-start justify-between gap-6 rounded-[18px] bg-[#ece5f8] p-7 sm:p-10 md:flex-row md:items-center"><div><h2 id="join-title" className="text-3xl font-bold tracking-tight">Você é psicóloga?</h2><p className="mt-3 text-muted-foreground">Conheça a proposta da NetNeuro e faça parte de uma rede de cuidado.</p></div><Button asChild size="lg"><Link href="/profissional">Conhecer a área profissional <ArrowRight aria-hidden="true" /></Link></Button></div></section>
      <section id="duvidas" aria-labelledby="faq-title" className="site-wrap py-12 sm:py-16"><div className="mx-auto max-w-3xl"><h2 id="faq-title" className="section-title mb-5">Perguntas frequentes</h2>
        {[
          ['Preciso criar conta para ver as psicólogas?', 'Não. Você pode explorar os perfis publicados e consultar os horários sem cadastro.'],
          ['Como os perfis são publicados?', 'A psicóloga faz o cadastro inicial. A administração revisa os dados e registra a conferência manual do CRP antes de aprovar a publicação. Não há consulta automática ao conselho.'],
          ['Já posso agendar e pagar uma consulta?', 'Nos ambientes de teste habilitados, pacientes adultos com cadastro completo podem reservar horários com profissionais aprovadas e testar o pagamento pelo PayPal Sandbox, sem dinheiro real. Use apenas dados fictícios. A operação com dinheiro real ainda não está liberada. A videochamada interna ainda não está integrada.'],
        ].map(([question, answer]) => <details key={question} className="group border-b border-border"><summary className="flex min-h-16 list-none items-center justify-between gap-4 py-5 text-sm font-semibold [&::-webkit-details-marker]:hidden">{question}<ChevronDown aria-hidden="true" className="size-4 shrink-0 transition-transform group-open:rotate-180" /></summary><p className="pb-5 pr-6 text-sm text-muted-foreground">{answer}</p></details>)}
        <p className="development-note mt-7">Ambiente em desenvolvimento. Use apenas dados fictícios nos testes. Navegar pelo catálogo não reserva horário nem inicia pagamento. Reservas de teste exigem confirmação na área do paciente; pagamentos usam PayPal Sandbox, sem dinheiro real.</p>
      </div></section>
    </main>
    <SiteFooter />
  </>
}
