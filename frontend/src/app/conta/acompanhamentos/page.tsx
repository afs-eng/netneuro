import Link from 'next/link'
import { AccountAccess } from '@/components/account-access'
import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'
import { getProfessional } from '@/lib/public-professionals'

export default async function CarePage({ searchParams }: {
  searchParams: Promise<{ profissional?: string | string[] }>
}) {
  const { profissional } = await searchParams
  const selected = typeof profissional === 'string' && /^[1-9]\d{0,9}$/.test(profissional)
    ? await getProfessional(profissional) : null
  const professional = selected && selected !== 'not-found' ? selected : undefined
  return <><SiteHeader /><main id="main-content" tabIndex={-1} className="mx-auto min-h-[70vh] max-w-3xl px-5 py-8 sm:px-8 sm:py-12">
    <Link href="/conta" className="inline-flex min-h-11 items-center font-medium underline">Voltar à minha conta</Link>
    <h1 className="mt-6 text-3xl font-semibold tracking-tight">Meus acompanhamentos</h1>
    <p className="development-note mt-5">Em desenvolvimento: use somente dados fictícios. Não envie informações clínicas.</p>
    {professional && <p className="mt-4 break-words">Profissional escolhida: {professional.display_name}. Entre como paciente para solicitar o acompanhamento.</p>}
    {profissional !== undefined && !professional && <p role="alert" className="mt-4">Não foi possível selecionar esta profissional. Consulte novamente o catálogo.</p>}
    <AccountAccess patientSection="care" careProfessional={professional ? { id: professional.id, display_name: professional.display_name } : undefined} />
  </main><SiteFooter /></>
}
