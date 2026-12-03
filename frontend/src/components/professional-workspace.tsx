'use client'

import Link from 'next/link'
import { useEffect, useState } from 'react'
import { ReloadButton } from '@/components/reload-button'

type OwnProfile = {
  id: number
  display_name: string
  crp: string
  specialty: string
  approach: string
  bio: string
  review_status: 'pending' | 'approved' | 'suspended'
  crp_verified_at: string | null
}

const reviewLabels = {
  pending: 'Aguardando análise administrativa',
  approved: 'Perfil aprovado',
  suspended: 'Perfil suspenso',
}

export function ProfessionalWorkspace() {
  const [profile, setProfile] = useState<OwnProfile | null>(null)
  const [error, setError] = useState('')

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
    <section aria-labelledby="review-title">
      <h3 id="review-title" className="!text-lg">Situação do cadastro</h3>
      <p className="font-semibold !text-primary">{reviewLabels[profile.review_status] || 'Situação não disponível'}</p>
      <p className="text-sm !text-foreground">{profile.review_status === 'approved'
        ? 'Seu perfil passou pela análise administrativa. A consulta automática ao conselho não está integrada.'
        : 'Seu perfil não aparece no catálogo público. A revisão e a conferência do CRP são feitas pela administração.'}</p>
      {profile.review_status === 'approved' && <Link href={`/psicologas/${profile.id}`} className="inline-flex min-h-11 items-center font-semibold underline">Ver meu perfil público</Link>}
    </section>
    <section className="mt-6" aria-labelledby="own-profile-title">
      <h3 id="own-profile-title" className="!text-lg">Meu perfil profissional</h3>
      <dl className="grid gap-4 text-sm sm:grid-cols-2">
        <div><dt>Nome público</dt><dd className="mt-1 break-words font-semibold">{profile.display_name}</dd></div>
        <div><dt>CRP informado</dt><dd className="mt-1 font-semibold">{profile.crp}</dd></div>
        <div><dt>Especialidade</dt><dd className="mt-1 break-words font-semibold">{profile.specialty}</dd></div>
        <div><dt>Abordagem</dt><dd className="mt-1 break-words font-semibold">{profile.approach}</dd></div>
        <div className="sm:col-span-2"><dt>Apresentação</dt><dd className="mt-1 whitespace-pre-wrap break-words">{profile.bio || 'Ainda não informada. A edição do perfil será disponibilizada em uma próxima etapa.'}</dd></div>
      </dl>
    </section>
    <section className="mt-8 border-t border-border pt-6" aria-labelledby="work-title">
      <h3 id="work-title" className="!text-lg">Seu espaço de trabalho</h3>
      <p className="text-sm !text-foreground">Esta área está sendo construída. Nenhum atendimento real pode ser realizado por aqui ainda.</p>
      <ul className="space-y-3 text-sm">
        <li><strong>Agenda e disponibilidade</strong> — em implantação.</li>
        <li><strong>Sala de atendimento</strong> — videochamada ainda não integrada.</li>
        <li><strong>Notas fiscais e repasses</strong> — integração financeira pendente.</li>
      </ul>
    </section>
  </div>
}
