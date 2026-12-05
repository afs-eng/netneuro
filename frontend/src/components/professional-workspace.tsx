'use client'

import Link from 'next/link'
import { useEffect, useRef, useState } from 'react'
import { ReloadButton } from '@/components/reload-button'
import { Button } from '@/components/ui/button'
import { ProfessionalProfileEditor } from '@/components/professional-profile-editor'
import { ProfessionalSchedulingPreferences } from '@/components/professional-scheduling-preferences'
import { ProfessionalAvailabilityEditor } from '@/components/professional-availability-editor'
import type { OwnProfile } from '@/lib/professional-profile'

const reviewLabels = {
  pending: 'Aguardando análise administrativa',
  approved: 'Perfil aprovado',
  suspended: 'Perfil suspenso',
}

export function ProfessionalWorkspace() {
  const [profile, setProfile] = useState<OwnProfile | null>(null)
  const [error, setError] = useState('')
  const [editing, setEditing] = useState(false)
  const [message, setMessage] = useState('')
  const editButton = useRef<HTMLButtonElement>(null)

  function finishEditing(updated?: OwnProfile) {
    if (updated) {
      setMessage(updated.revision === profile?.revision ? 'Nenhuma alteração foi feita no perfil.'
        : 'Perfil salvo. As alterações aguardam análise administrativa antes de aparecer no catálogo.')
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

  return <div className="mt-8 border-t border-border pt-6">
    <nav aria-label="Seções da área profissional" className="mb-7 flex flex-wrap gap-2 border-b border-border pb-5 text-sm">
      <a href="#situacao" className="inline-flex min-h-11 items-center rounded-md bg-secondary px-4 font-medium">Situação do cadastro</a>
      <a href="#meu-perfil" className="inline-flex min-h-11 items-center rounded-md px-4 hover:bg-secondary">Meu perfil</a>
      <a href="#minha-agenda" className="inline-flex min-h-11 items-center rounded-md px-4 hover:bg-secondary">Minha agenda</a>
    </nav>
    <section id="situacao" aria-labelledby="review-title" className="rounded-xl bg-secondary/70 p-5">
      <h3 id="review-title" className="!text-lg">Situação do cadastro</h3>
      <p className="my-3 font-semibold !text-primary">{reviewLabels[profile.review_status] || 'Situação não disponível'}</p>
      <p className="text-sm !text-foreground">{profile.review_status === 'approved'
        ? 'Seu perfil passou pela análise administrativa. A consulta automática ao conselho não está integrada.'
        : 'Seu perfil não aparece no catálogo público. A revisão e a conferência do CRP são feitas pela administração.'}</p>
      {profile.review_status === 'approved' && <Link href={`/psicologas/${profile.id}`} className="inline-flex min-h-11 items-center font-semibold underline">Ver meu perfil público</Link>}
    </section>
    <section id="meu-perfil" className="mt-8 border-t border-border pt-6" aria-labelledby="own-profile-title">
      <h3 id="own-profile-title" className="mb-5 text-lg font-semibold">Meu perfil profissional</h3>
      {message && <p role="status" className="!text-foreground">{message}</p>}
      <dl className="grid gap-4 text-sm sm:grid-cols-2">
        <div><dt>Nome público</dt><dd className="mt-1 break-words font-semibold">{profile.display_name}</dd></div>
        <div><dt>CRP informado</dt><dd className="mt-1 font-semibold">{profile.crp}</dd></div>
        <div><dt>Especialidade</dt><dd className="mt-1 break-words font-semibold">{profile.specialty}</dd></div>
        <div><dt>Abordagem</dt><dd className="mt-1 break-words font-semibold">{profile.approach}</dd></div>
        <div className="sm:col-span-2"><dt>Apresentação</dt><dd className="mt-1 whitespace-pre-wrap break-words">{profile.bio || 'Ainda não informada.'}</dd></div>
      </dl>
      {profile.review_status === 'suspended' ? <p className="mt-5 text-sm !text-foreground">A edição está bloqueada enquanto o perfil estiver suspenso. Solicite revisão à administração.</p>
        : editing ? <ProfessionalProfileEditor profile={profile} onSaved={finishEditing} onCancel={() => finishEditing()} />
          : <Button ref={editButton} type="button" variant="outline" className="mt-5 min-h-11" onClick={() => { setMessage(''); setEditing(true) }}>Editar perfil profissional</Button>}
    </section>
    <div id="minha-agenda" className="mt-8 border-t border-border pt-6">
      <h3 className="text-lg font-semibold">Minha agenda</h3>
      <p className="mt-2 text-sm text-muted-foreground">Defina a duração, o intervalo e os períodos em que pode atender. Estas configurações não alteram a aprovação do perfil.</p>
      <ProfessionalSchedulingPreferences suspended={profile.review_status === 'suspended'} />
      <ProfessionalAvailabilityEditor suspended={profile.review_status === 'suspended'} />
    </div>
    <section className="mt-8 border-t border-border pt-6" aria-labelledby="work-title">
      <h3 id="work-title" className="!text-lg">Seu espaço de trabalho</h3>
      <p className="text-sm !text-foreground">Esta área está sendo construída. Nenhum atendimento real pode ser realizado por aqui ainda.</p>
      <ul className="space-y-3 text-sm">
        <li><strong>Reservas de consulta</strong> — confirmação e bloqueio por atendimento ainda em implantação.</li>
        <li><strong>Sala de atendimento</strong> — videochamada ainda não integrada.</li>
        <li><strong>Notas fiscais e repasses</strong> — integração financeira pendente.</li>
      </ul>
    </section>
  </div>
}
