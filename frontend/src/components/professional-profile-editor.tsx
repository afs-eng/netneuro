'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { ReloadButton } from '@/components/reload-button'
import { requestSession, responseError } from '@/lib/session-api'
import type { OwnProfile } from '@/lib/professional-profile'

export function ProfessionalProfileEditor({ profile, onSaved, onCancel }: {
  profile: OwnProfile
  onSaved: (profile: OwnProfile) => void
  onCancel: () => void
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [conflict, setConflict] = useState(false)
  const firstInput = useRef<HTMLInputElement>(null)
  const request = useRef<AbortController | null>(null)

  useEffect(() => {
    firstInput.current?.focus()
    return () => request.current?.abort()
  }, [])

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || conflict) return
    const data = Object.fromEntries(new FormData(event.currentTarget).entries()) as Record<string, string>
    const controller = new AbortController()
    request.current = controller
    setBusy(true)
    setError('')
    try {
      const response = await requestSession('/api/v1/me/professional/', 'PATCH', {
        ...data, revision: profile.revision,
      }, controller.signal)
      if (!response.ok) {
        if (response.status === 409) setConflict(true)
        throw new Error(await responseError(response))
      }
      const updated: OwnProfile = await response.json()
      if (!controller.signal.aborted) onSaved(updated)
    } catch (error) {
      if (!controller.signal.aborted) setError(error instanceof Error && !(error instanceof TypeError)
        ? error.message : 'Falha de conexão. Seus campos foram mantidos; confira os dados antes de tentar novamente.')
    } finally { if (!controller.signal.aborted) setBusy(false) }
  }

  const inputClass = 'mt-2 block min-h-11 w-full rounded-md border border-input bg-white px-3 py-2'
  return <form onSubmit={save} className="mt-5 space-y-4" aria-label="Editar perfil profissional" aria-busy={busy}>
    <p id="profile-review-warning" className="rounded-md bg-secondary p-4 text-sm !text-foreground">
      Alterações no nome público, especialidade, abordagem ou apresentação voltam para análise. Se seu perfil estiver publicado, ele sairá do catálogo até uma nova aprovação. O CRP só pode ser corrigido pela administração.
    </p>
    {error && <p id="profile-save-error" role="alert" className="!text-destructive">{error}</p>}
    {conflict && <div className="space-y-3">
      <p className="text-sm !text-foreground">Seu texto continua no formulário. Copie o que desejar preservar antes de recarregar para obter a versão atual.</p>
      <ReloadButton />
    </div>}
    <fieldset disabled={busy} className="space-y-4" aria-describedby={`profile-review-warning${error ? ' profile-save-error' : ''}`}>
      <legend className="sr-only">Dados do perfil e contato privado</legend>
      <label htmlFor="profile-display-name" className="block text-sm font-medium">Nome público
        <input ref={firstInput} id="profile-display-name" name="display_name" defaultValue={profile.display_name} maxLength={150} required className={inputClass} />
      </label>
      <label htmlFor="profile-specialty" className="block text-sm font-medium">Especialidade
        <input id="profile-specialty" name="specialty" defaultValue={profile.specialty} maxLength={120} required className={inputClass} />
      </label>
      <label htmlFor="profile-approach" className="block text-sm font-medium">Abordagem
        <input id="profile-approach" name="approach" defaultValue={profile.approach} maxLength={150} required className={inputClass} />
      </label>
      <label htmlFor="profile-bio" className="block text-sm font-medium">Apresentação pública
        <textarea id="profile-bio" name="bio" defaultValue={profile.bio} maxLength={2000} rows={6} className={`${inputClass} resize-y`} aria-describedby="profile-bio-help" />
      </label>
      <p id="profile-bio-help" className="text-sm !text-foreground">Até 2.000 caracteres. Descreva sua atuação profissional; não inclua dados de pacientes, prontuários ou informações clínicas de terceiros.</p>
      <label htmlFor="profile-whatsapp" className="block text-sm font-medium">WhatsApp para atendimentos (privado)
        <input id="profile-whatsapp" name="whatsapp_phone" type="tel" autoComplete="tel" defaultValue={profile.whatsapp_phone ?? ''} maxLength={16} pattern="\+[1-9][0-9]{7,14}" placeholder="+55DDDNUMERO" className={inputClass} aria-describedby="profile-whatsapp-help" />
      </label>
      <p id="profile-whatsapp-help" className="text-sm !text-foreground">Informe +, código do país, DDD e número, sem espaços. Não aparece no catálogo. Ao salvar, você autoriza disponibilizar esse número aos pacientes participantes de consultas pagas e confirmadas. A conversa e a chamada são externas, iniciadas manualmente; os participantes podem ver seus números no WhatsApp. Não inclua contato na apresentação pública. Alterar somente este campo não retira seu perfil do catálogo. Deixe vazio para remover.</p>
      <div className="flex flex-wrap gap-3">
        <Button type="submit" className="min-h-11" disabled={busy || conflict}>{busy ? 'Salvando…' : 'Salvar alterações'}</Button>
        <Button type="button" variant="outline" className="min-h-11" onClick={onCancel} disabled={busy}>Cancelar edição</Button>
      </div>
    </fieldset>
  </form>
}
