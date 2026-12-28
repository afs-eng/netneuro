'use client'

import Link from 'next/link'
import { useEffect, useRef, useState } from 'react'
import { ReloadButton } from '@/components/reload-button'
import { Button } from '@/components/ui/button'
import { ProfessionalProfileEditor } from '@/components/professional-profile-editor'
import { ProfessionalSchedulingPreferences } from '@/components/professional-scheduling-preferences'
import { ProfessionalAvailabilityEditor } from '@/components/professional-availability-editor'
import type { OwnProfile } from '@/lib/professional-profile'
import { CareWorkspace } from '@/components/care-workspace'
import { ClinicalWorkspace } from '@/components/clinical-workspace'
import { ConsultationsWorkspace } from '@/components/consultations-workspace'
import { RemunerationPanel } from '@/components/remuneration-panel'

const reviewLabels = {
  pending: 'Aguardando análise administrativa',
  approved: 'Perfil aprovado',
  suspended: 'Perfil suspenso',
}

export type ProfessionalSection = 'overview' | 'agenda' | 'profile' | 'review' | 'patients' | 'records' | 'consultations' | 'finance'

const sections = [
  { section: 'overview', href: '/profissional', label: 'Visão geral' },
  { section: 'agenda', href: '/profissional/agenda', label: 'Minha agenda' },
  { section: 'consultations', href: '/profissional/consultas', label: 'Minhas consultas' },
  { section: 'finance', href: '/profissional/financeiro', label: 'Meu financeiro' },
  { section: 'patients', href: '/profissional/pacientes', label: 'Meus pacientes' },
  { section: 'profile', href: '/profissional/perfil', label: 'Meu perfil' },
  { section: 'review', href: '/profissional/cadastro', label: 'Situação do cadastro' },
] as const

export function ProfessionalWorkspace({ section = 'overview', relationshipId, onClinicalDirtyChange, children }: {
  children?: React.ReactNode
  section?: ProfessionalSection; relationshipId?: number; onClinicalDirtyChange: (dirty: boolean) => void
}) {
  const [profile, setProfile] = useState<OwnProfile | null>(null)
  const [error, setError] = useState('')
  const [editing, setEditing] = useState(false)
  const [preferencesRevision, setPreferencesRevision] = useState(0)
  const [message, setMessage] = useState('')
  const editButton = useRef<HTMLButtonElement>(null)
  const NavigationLink = section === 'records' ? 'a' : Link

  function finishEditing(updated?: OwnProfile) {
    if (updated) {
      setMessage(updated.revision === profile?.revision ? 'Nenhuma alteração foi feita no perfil.'
        : updated.review_status === 'pending'
          ? 'Perfil salvo. Os dados públicos aguardam análise administrativa antes de aparecer no catálogo.'
          : 'Contato privado atualizado. A situação do perfil foi preservada.')
      setProfile(updated)
    }
    setEditing(false)
    requestAnimationFrame(() => editButton.current?.focus())
  }

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/v1/me/professional/', { cache: 'no-store', credentials: 'same-origin', signal: controller.signal })
      .then(async response => {
        if (!response.ok) {
          throw new Error(response.status === 403 ? 'Sua sessão expirou ou não tem permissão. Entre novamente.'
            : response.status === 404 ? 'Não há um perfil profissional vinculado a esta conta. Solicite revisão à administração.'
              : 'Não foi possível carregar seu perfil profissional. Tente novamente.')
        }
        const data: OwnProfile = await response.json()
        if (!controller.signal.aborted) setProfile(data)
      })
      .catch(error => {
        if (!controller.signal.aborted) setError(error instanceof Error && !(error instanceof TypeError)
          ? error.message : 'Falha de conexão ao carregar seu perfil.')
      })
    return () => controller.abort()
  }, [])

  if (error) return <div role="alert" className="mt-6 border-t border-border pt-6">
    <p className="!text-destructive">{error}</p>
    <ReloadButton />
  </div>
  if (!profile) return <p role="status" className="mt-6 !text-foreground">Carregando seu perfil profissional…</p>

  return <div className="mt-5 border-t border-border pt-4">
    <div className="grid min-w-0 gap-6 lg:grid-cols-[13rem_minmax(0,1fr)]">
    <nav aria-label="Seções da área profissional" className="flex flex-wrap content-start gap-2 text-sm lg:flex-col">
      {sections.map(item => <NavigationLink key={item.section} href={item.href} aria-current={section === item.section || (section === 'records' && item.section === 'patients') ? 'page' : undefined}
        className={`inline-flex min-h-11 items-center rounded-md px-4 font-medium ${section === item.section || (section === 'records' && item.section === 'patients') ? 'bg-secondary text-primary' : 'hover:bg-secondary'}`}>{item.label}</NavigationLink>)}
    </nav>
    <div className="min-w-0">
    {section === 'patients' && <CareWorkspace audience="professional" />}
    {section === 'consultations' && <ConsultationsWorkspace audience="professional" />}
    {section === 'finance' && <RemunerationPanel />}
    {section === 'records' && relationshipId && <ClinicalWorkspace key={relationshipId} relationshipId={relationshipId} onDirtyChange={onClinicalDirtyChange} />}
    {section === 'overview' && <section aria-labelledby="workspace-overview-title">
      <h3 id="workspace-overview-title" className="text-xl font-semibold">Organize seu trabalho</h3>
      <p className="mt-3 !text-foreground">Configure os horários oferecidos e mantenha seu perfil atualizado. A agenda atual organiza disponibilidade, não consultas reservadas.</p>
      <div className="mt-5 grid gap-4 sm:grid-cols-2">
        {sections.filter(item => item.section !== 'overview').map(item => <Link key={item.section} href={item.href}
          className="rounded-xl border border-border bg-white p-5 font-semibold underline underline-offset-4">{item.label}</Link>)}
      </div>
      <p className="mt-5 text-sm !text-foreground">{reviewLabels[profile.review_status] || 'Situação não disponível'}</p>
    </section>}
    {section === 'agenda' && <div id="minha-agenda">
      <h3 className="mb-4 text-xl font-semibold">Minha agenda de disponibilidade</h3>
      <ProfessionalAvailabilityEditor suspended={profile.review_status === 'suspended'} professionalId={profile.id} preferencesRevision={preferencesRevision} />
      <details className="mt-4 mb-8 rounded-xl border border-border px-5">
        <summary className="min-h-14 py-4 text-sm font-semibold">Duração dos atendimentos e intervalo</summary>
        <div className="pb-6"><ProfessionalSchedulingPreferences suspended={profile.review_status === 'suspended'} onSaved={() => setPreferencesRevision(value => value + 1)} /></div>
      </details>
    </div>}
    {section === 'review' && <section id="situacao" aria-labelledby="review-title" className="rounded-xl bg-secondary/70 p-5">
      <h3 id="review-title" className="!text-lg">Situação do cadastro</h3>
      <p className="my-3 font-semibold !text-primary">{reviewLabels[profile.review_status] || 'Situação não disponível'}</p>
      <p className="text-sm !text-foreground">{profile.review_status === 'approved'
        ? 'Seu perfil passou pela análise administrativa. A consulta automática ao conselho não está integrada.'
        : 'Seu perfil não aparece no catálogo público. A revisão e a conferência do CRP são feitas pela administração.'}</p>
      {profile.review_status === 'approved' && <Link href={`/psicologas/${profile.id}`} className="inline-flex min-h-11 items-center font-semibold underline">Ver meu perfil público</Link>}
    </section>}
    {section === 'profile' && <section id="meu-perfil" aria-labelledby="own-profile-title">
      {children}
      <h3 id="own-profile-title" className="mb-5 text-lg font-semibold">Meu perfil profissional</h3>
      {message && <p role="status" className="!text-foreground">{message}</p>}
      <dl className="grid gap-4 text-sm sm:grid-cols-2">
        <div><dt>Nome público</dt><dd className="mt-1 break-words font-semibold">{profile.display_name}</dd></div>
        <div><dt>CRP informado</dt><dd className="mt-1 font-semibold">{profile.crp}</dd></div>
        <div><dt>Especialidade</dt><dd className="mt-1 break-words font-semibold">{profile.specialty}</dd></div>
        <div><dt>Abordagem</dt><dd className="mt-1 break-words font-semibold">{profile.approach}</dd></div>
        <div className="sm:col-span-2"><dt>Apresentação</dt><dd className="mt-1 whitespace-pre-wrap break-words">{profile.bio || 'Ainda não informada.'}</dd></div>
        <div className="sm:col-span-2"><dt>WhatsApp para atendimentos (privado)</dt><dd className="mt-1 break-words">{profile.whatsapp_phone || 'Não cadastrado. Edite o perfil para informar.'}</dd></div>
      </dl>
      {profile.review_status === 'suspended' ? <p className="mt-5 text-sm !text-foreground">A edição está bloqueada enquanto o perfil estiver suspenso. Solicite revisão à administração.</p>
        : editing ? <ProfessionalProfileEditor profile={profile} onSaved={finishEditing} onCancel={() => finishEditing()} />
          : <Button ref={editButton} type="button" variant="outline" className="mt-5 min-h-11" onClick={() => { setMessage(''); setEditing(true) }}>Editar perfil profissional</Button>}
    </section>}
    </div>
    </div>
    <section className="mt-8 border-t border-border pt-6" aria-labelledby="work-title">
      <h3 id="work-title" className="!text-lg">Seu espaço de trabalho</h3>
      <p className="text-sm !text-foreground">Esta área está sendo construída. Nenhum atendimento real pode ser realizado por aqui ainda.</p>
      <ul className="space-y-3 text-sm">
        <li><strong>Minhas consultas</strong> — os agendamentos aparecem após a confirmação do pagamento de teste pelo PayPal Sandbox.</li>
        <li><strong>Contato para atendimento</strong> — WhatsApp privado da profissional em consultas de teste confirmadas; chamada manual fora da plataforma, sem sala integrada.</li>
        <li><strong>Prontuário</strong> — rascunhos, finalização interna e adendos para vínculos adultos autorizados, somente em desenvolvimento; documentos ainda pendentes. O vínculo não libera registros de outras profissionais.</li>
        <li><strong>Notas fiscais e repasses</strong> — integração financeira pendente.</li>
      </ul>
    </section>
  </div>
}
