import Link from 'next/link'
import { AccountAccess } from '@/components/account-access'
import { SiteHeader } from '@/components/site-header'
import { SiteFooter } from '@/components/site-footer'
import { getProfessional } from '@/lib/public-professionals'

export default async function ConsultationsPage({ searchParams }: {
  searchParams: Promise<{ profissional?: string | string[]; horario?: string | string[] }>
}) {
  const { profissional, horario } = await searchParams
  const validId = typeof profissional === 'string' && /^[1-9]\d{0,9}$/.test(profissional)
  const validTime = typeof horario === 'string' && horario.length <= 40
    && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})$/.test(horario)
    && Number.isFinite(Date.parse(horario))
  const profile = validId ? await getProfessional(profissional) : null
  const selection = profile && profile !== 'not-found' && validTime
    ? { professionalId: profile.id, professionalName: profile.display_name, startsAt: horario } : undefined
  return <><SiteHeader /><main id="main-content" tabIndex={-1} className="mx-auto min-h-[70vh] max-w-3xl px-5 py-8 sm:px-8 sm:py-12">
    <Link href="/psicologas" className="inline-flex min-h-11 items-center font-medium underline">Voltar ao catálogo</Link>
    <h1 className="mt-6 text-3xl font-semibold tracking-tight">Minhas consultas</h1>
    {(profissional !== undefined || horario !== undefined) && !selection && <p role="alert" className="mt-4">Não foi possível recuperar a escolha. Consulte novamente a agenda no catálogo.</p>}
    <AccountAccess patientSection="consultations" bookingSelection={selection} />
  </main><SiteFooter /></>
}
