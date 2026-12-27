'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'
import type { Account } from '@/components/account-access'
import { formatPhone } from '@/components/patient-fields'
import { Button } from '@/components/ui/button'
import { EmailCode } from '@/components/email-code'
import { AsaasCustomer } from '@/components/asaas-customer'
import { requestSession, responseError } from '@/lib/session-api'

type Profile = Account & {
  email_verified: boolean; mail_enabled: boolean
  revision: string; full_name: string; birth_date: string | null
  phone: string | null; has_patient: boolean; has_cpf: boolean
}
const input = 'mt-1 block min-h-11 w-full min-w-0 rounded-md border border-input bg-white px-3 py-2 text-base font-normal'
const path = '/api/v1/me/profile/'

export function PersonalData({ account, onSaved }: { account: Account; onSaved: (account: Account) => void }) {
  const [profile, setProfile] = useState<Profile | null>(null)
  const [editing, setEditing] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const action = useRef<AbortController | null>(null)
  const editButton = useRef<HTMLButtonElement>(null)
  const feedback = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const controller = new AbortController()
    fetch(path, { cache: 'no-store', signal: controller.signal }).then(async response => {
      if (!response.ok) throw new Error()
      const own: Profile = await response.json()
      if (own.id !== account.id) throw new Error()
      if (!controller.signal.aborted) setProfile(own)
    }).catch(() => {
      if (!controller.signal.aborted) setError('Não foi possível carregar seus dados. Recarregue a página e confira a sessão.')
    })
    return () => { controller.abort(); action.current?.abort() }
  }, [account.id])

  function closeEditor() {
    setEditing(false); setError('')
    requestAnimationFrame(() => editButton.current?.focus())
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!profile || action.current) return
    const form = new FormData(event.currentTarget)
    const changes: Record<string, string> = {}
    for (const key of ['full_name', 'email', 'birth_date'] as const) {
      const value = form.get(key)
      if (typeof value === 'string' && value.trim() !== profile[key]) changes[key] = value.trim()
    }
    const phone = form.get('phone')
    if (typeof phone === 'string' && phone !== formatPhone(profile.phone ?? '')) changes.phone = phone
    if (!Object.keys(changes).length) { setNotice('Nenhum dado foi alterado.'); closeEditor(); return }
    const controller = new AbortController()
    action.current = controller
    setBusy(true); setError('')
    try {
      const result = await requestSession(path, 'PATCH', {
        ...changes, revision: profile.revision, current_password: String(form.get('current_password')),
      }, controller.signal)
      if (!result.ok) throw new Error(await responseError(result))
      const updated: Profile = await result.json()
      if (controller.signal.aborted) return
      const { id, role, first_name, last_name, email } = updated
      onSaved({ id, role, first_name, last_name, email })
      setProfile(updated)
      setNotice('Dados salvos.' + (profile.email !== email ? ' Use o novo e-mail no próximo acesso.' : '')
        + (profile.phone !== updated.phone ? ' Para compartilhar o novo número, autorize o contato em Minhas consultas.' : ''))
      closeEditor()
    } catch (cause) {
      if (!controller.signal.aborted) {
        setError(cause instanceof Error && !(cause instanceof TypeError) ? cause.message : 'Falha de conexão. Recarregue a página para conferir os dados.')
        requestAnimationFrame(() => feedback.current?.focus())
      }
    } finally {
      action.current = null
      if (!controller.signal.aborted) setBusy(false)
    }
  }

  if (!profile) return error ? <p role="alert">{error}</p> : <p role="status">Carregando seus dados…</p>
  return <section aria-labelledby="personal-title" className="my-6 min-w-0 space-y-4 border-b border-border pb-6">
    <h3 id="personal-title" className="text-xl font-semibold">Dados pessoais</h3>
    {account.role === 'professional' && <p className="text-sm">O nome da conta é privado. Edite o nome público e o WhatsApp em Meu perfil profissional.</p>}
    <div ref={feedback} tabIndex={-1}>
      {notice && <p role="status" className="rounded-lg bg-secondary p-3 text-sm">{notice}</p>}
      {error && <p role="alert" className="!text-destructive">{error}</p>}
    </div>
    {!editing ? <>
      <dl className="grid gap-4 text-sm sm:grid-cols-2">
        <div><dt>Nome completo</dt><dd className="break-words font-semibold">{profile.full_name || 'Não informado'}</dd></div>
        <div><dt>E-mail de acesso</dt><dd className="break-all font-semibold">{profile.email || 'Não informado'}</dd></div>
        {profile.birth_date && <div><dt>Data de nascimento</dt><dd className="font-semibold">{profile.birth_date.split('-').reverse().join('/')}</dd></div>}
        {profile.has_patient && <div><dt>Telefone / WhatsApp</dt><dd className="font-semibold">{profile.phone ? formatPhone(profile.phone) : 'Não informado'}</dd></div>}
        {profile.has_cpf && <div><dt>CPF</dt><dd className="font-semibold">Cadastrado · protegido</dd></div>}
      </dl>
      <Button type="button" ref={editButton} onClick={() => { setNotice(''); setEditing(true) }}>Editar meus dados</Button>
      {profile.email_verified ? <p role="status" className="text-sm font-medium">E-mail confirmado</p>
        : profile.mail_enabled && profile.email && <EmailCode key={profile.email} email={profile.email} />}
    </> : <form onSubmit={save} aria-busy={busy}>
      <fieldset disabled={busy} className="grid min-w-0 gap-4 text-sm font-medium sm:grid-cols-2">
        <legend className="sr-only">Editar meus dados</legend>
        <label className="sm:col-span-2">Nome completo<input required autoFocus autoComplete="name" name="full_name" maxLength={150} defaultValue={profile.full_name} className={input} /></label>
        <label className="sm:col-span-2">E-mail de acesso<input type="email" required autoComplete="email" name="email" maxLength={254} defaultValue={profile.email} className={input} /></label>
        {profile.birth_date && <label>Data de nascimento<input required type="date" autoComplete="bday" name="birth_date" defaultValue={profile.birth_date} className={input} /></label>}
        {profile.has_patient && <label>Telefone / WhatsApp<input type="tel" name="phone" autoComplete="tel-national" required={!!profile.phone} defaultValue={formatPhone(profile.phone ?? '')} onChange={e => { e.target.value = formatPhone(e.target.value) }} className={input} /></label>}
        {profile.has_patient && <p className="rounded-lg bg-secondary p-3 font-normal sm:col-span-2">Se trocar o número, você precisará autorizar novamente o contato pelo WhatsApp em cada consulta.</p>}
        <label className="sm:col-span-2">Senha atual<input type="password" name="current_password" autoComplete="current-password" required maxLength={128} className={input} /></label>
        <div className="flex flex-wrap gap-2 sm:col-span-2">
          <Button type="submit">{busy ? 'Salvando…' : 'Salvar alterações'}</Button>
          <Button type="button" variant="outline" onClick={closeEditor}>Cancelar</Button>
        </div>
      </fieldset>
    </form>}
    {account.role === 'patient' && profile.has_patient && profile.has_cpf && <AsaasCustomer key={account.id} />}
  </section>
}
