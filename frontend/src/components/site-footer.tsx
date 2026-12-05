import Link from 'next/link'

export function SiteFooter() {
  return <footer className="bg-[#2e2344] text-[#eee7f8]">
    <div className="site-wrap grid gap-8 py-10 md:grid-cols-[1.5fr_1fr_1fr]">
      <div>
        <Link href="/" className="inline-flex min-h-11 items-center gap-2 text-2xl font-bold tracking-tight"><span className="brand-mark" aria-hidden="true">n</span> netneuro.</Link>
        <p className="mt-3 max-w-sm text-sm text-[#d1c6e0]">Psicologia online. Informação e autonomia para escolher com quem conversar.</p>
      </div>
      <nav aria-label="Para pacientes" className="flex flex-col items-start text-sm">
        <h2 className="mb-2 font-semibold">Para pacientes</h2>
        <Link href="/psicologas" className="inline-flex min-h-11 items-center hover:underline">Encontrar psicóloga</Link>
        <Link href="/conta" className="inline-flex min-h-11 items-center hover:underline">Área do paciente</Link>
        <Link href="/#duvidas" className="inline-flex min-h-11 items-center hover:underline">Perguntas frequentes</Link>
      </nav>
      <nav aria-label="Para profissionais" className="flex flex-col items-start text-sm">
        <h2 className="mb-2 font-semibold">Para profissionais</h2>
        <Link href="/profissional" className="inline-flex min-h-11 items-center hover:underline">Acesso profissional</Link>
        <p className="mt-2 max-w-xs text-[#d1c6e0]">O cadastro inicial passa por análise administrativa antes da publicação.</p>
      </nav>
    </div>
    <div className="site-wrap border-t border-white/15 py-5 text-xs leading-relaxed text-[#d1c6e0]">
      Ambiente em desenvolvimento. Não é um serviço de urgência. Em emergência, procure atendimento presencial ou ligue 192 (SAMU).
    </div>
  </footer>
}
