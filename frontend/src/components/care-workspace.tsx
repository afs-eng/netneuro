'use client'

import Link from 'next/link'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { requestSession, responseError } from '@/lib/session-api'

export type CareProfessional = { id: number; display_name: string }
type Profile = { full_name: string; birth_date: string }
type CareLink = {
  id: number; patient_name: string; professional_id: number; professional_name: string
  status: 'pending' | 'active' | 'closed' | 'withdrawn'
  closure_requested_at: string | null; closed_at: string | null
  closure_reason: 'patient_request' | 'professional_decision' | ''
  events: { kind: 'requested' | 'accepted' | 'closure_requested' | 'closed' | 'withdrawn'; created_at: string }[]
}
type CarePage = { count: number; next: string | null; results: CareLink[] }
const statuses = { pending: 'Aguardando aceite profissional', active: 'Vínculo ativo', closed: 'Acompanhamento encerrado', withdrawn: 'Solicitação retirada pelo paciente' }
const events = { requested: 'Solicitação do paciente', accepted: 'Aceite profissional', closure_requested: 'Paciente solicitou encerramento', closed: 'Encerramento profissional', withdrawn: 'Solicitação retirada pelo paciente' }
const inputClass = 'mt-1 block min-h-11 w-full rounded-md border border-input bg-white px-3 py-2'

export function CareWorkspace({ audience, professional }: {
  audience: 'patient' | 'professional'
  professional?: CareProfessional
}) {
  const [profile, setProfile] = useState<Profile | null>(null)
  const [records, setRecords] = useState<CarePage | null>(null)
  const [page, setPage] = useState(1)
  const [reload, setReload] = useState(0)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [confirm, setConfirm] = useState<{ id: number; action: 'accept' | 'close' | 'request-closure' | 'withdraw' } | null>(null)
  const [reason, setReason] = useState('professional_decision')
  const operation = useRef<AbortController | null>(null)
  const feedback = useRef<HTMLDivElement>(null)
  const listUrl = audience === 'professional' ? '/api/v1/me/professional/care-relationships/' : '/api/v1/me/care-relationships/'

  useEffect(() => () => operation.current?.abort(), [])
  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setLoading(true)
      setLoadError('')
      setRecords(null)
      try {
        const options = { cache: 'no-store' as const, credentials: 'same-origin' as const, signal: controller.signal }
        const response = await fetch(`${listUrl}?page=${page}`, options)
        if (!response.ok) throw new Error(await responseError(response))
        const data: CarePage = await response.json()
        let own: Profile | null = null
        if (audience === 'patient') {
          const profileResponse = await fetch('/api/v1/me/patient/', options)
          if (!profileResponse.ok) throw new Error(await responseError(profileResponse))
          own = (await profileResponse.json() as { profile: Profile | null }).profile
        }
        if (!controller.signal.aborted) { setRecords(data); setProfile(own) }
      } catch (cause) {
        if (!controller.signal.aborted) setLoadError(cause instanceof Error && !(cause instanceof TypeError)
          ? cause.message : 'Não foi possível carregar os vínculos. Tente novamente.')
      } finally { if (!controller.signal.aborted) setLoading(false) }
    }
    void load()
    return () => controller.abort()
  }, [listUrl, audience, page, reload])

  async function mutate(path: Parameters<typeof requestSession>[0], data: Record<string, string | number>, notice: string) {
    if (operation.current || loading) return
    const controller = new AbortController()
    operation.current = controller
    setBusy(true); setError(''); setMessage('')
    try {
      const response = await requestSession(path, 'POST', data, controller.signal)
      if (!response.ok) throw new Error(await responseError(response))
      if (!controller.signal.aborted) {
        setMessage(notice); setConfirm(null); setReload(value => value + 1)
        requestAnimationFrame(() => feedback.current?.focus())
      }
    } catch (cause) {
      if (!controller.signal.aborted) {
        setError(cause instanceof Error && !(cause instanceof TypeError) ? cause.message
          : 'Conexão interrompida. Recarregue os vínculos para conferir o resultado antes de repetir.')
        requestAnimationFrame(() => feedback.current?.focus())
      }
    } finally {
      if (operation.current === controller) operation.current = null
      if (!controller.signal.aborted) setBusy(false)
    }
  }

  function createProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = Object.fromEntries(new FormData(event.currentTarget).entries()) as Record<string, string>
    void mutate('/api/v1/me/patient/', data, 'Autocadastro salvo. Os dados são autodeclarados, não verificados.')
  }

  return <section className="my-6 min-w-0 space-y-5" aria-labelledby="care-title" aria-busy={loading || busy}>
    <h2 id="care-title" className="text-xl font-semibold">{audience === 'professional' ? 'Meus pacientes e solicitações' : 'Meus acompanhamentos'}</h2>
    <p className="text-sm !text-foreground">O acompanhamento clínico começa após o aceite profissional. Você pode agendar a primeira consulta pelo catálogo sem solicitar acompanhamento.</p>
    <div ref={feedback} tabIndex={-1}>
      {error && <p role="alert" className="!text-destructive">{error}</p>}
      {message && <p role="status">{message}</p>}
    </div>
    {loadError && <p role="alert" className="!text-destructive">{loadError}</p>}
    <Button variant="outline" disabled={busy || loading} onClick={() => { setConfirm(null); setReload(value => value + 1) }}>Recarregar vínculos</Button>
    {loading ? <p role="status">Carregando vínculos…</p> : records && <>
      {audience === 'patient' && <div className="space-y-4 rounded-xl border border-border p-4">
        {!profile ? <form onSubmit={createProfile} className="space-y-4">
          <h3 className="font-semibold">Seu cadastro de paciente adulto</h3>
          <p className="text-sm">Exclusivo para atendimento a você, com 18 anos ou mais. Não use dados de menores ou de outra pessoa. Identidade e idade ainda não são verificadas documentalmente.</p>
          <fieldset disabled={busy} className="space-y-4">
            <legend className="sr-only">Autocadastro adulto</legend>
            <label className="block" htmlFor="care-name">Seu nome completo<input id="care-name" name="full_name" required maxLength={150} autoComplete="name" className={inputClass} /></label>
            <label className="block" htmlFor="care-birth">Sua data de nascimento<input id="care-birth" name="birth_date" type="date" required className={inputClass} /></label>
            <Button type="submit" disabled={busy}>Salvar meu cadastro</Button>
          </fieldset>
        </form> : <p className="break-words">Cadastro de paciente: <strong>{profile.full_name}</strong> · Dados autodeclarados.</p>}
        {professional && !records.results.some(link => link.professional_id === professional.id) ? <div>
          <h3 className="break-words font-semibold">Solicitar acompanhamento com {professional.display_name}</h3>
          <p className="text-sm">Ao solicitar, você compartilha seu nome com esta profissional para análise do pedido. Não envie informações clínicas neste fluxo.</p>
          <Button className="mt-3 h-auto min-h-11 whitespace-normal" disabled={busy || !profile} onClick={() => void mutate('/api/v1/me/care-relationships/', { professional: professional.id }, 'Solicitação enviada. Aguarde o aceite da profissional.')}>Confirmar solicitação de acompanhamento</Button>
        </div> : <Link href="/psicologas" className="inline-flex min-h-11 items-center font-semibold underline">Escolher uma psicóloga no catálogo</Link>}
      </div>}
      <p className="text-sm">{records.count} vínculo(s). Somente participantes autorizados aparecem nesta lista.</p>
      {!records.results.length && <p>Nenhum vínculo disponível nesta conta.</p>}
      <ul className="space-y-4">
        {records.results.map(link => <li key={link.id} className="min-w-0 rounded-xl border border-border bg-white p-4">
          <h3 className="break-words font-semibold">{audience === 'professional' ? link.patient_name : link.professional_name}</h3>
          <p>{statuses[link.status]}</p>
          {link.closure_requested_at && <p className="text-sm">Encerramento solicitado pelo paciente. A profissional deve registrar a conclusão.</p>}
          {link.status === 'closed' && <p className="text-sm">Histórico preservado. Motivo: {link.closure_reason === 'patient_request' ? 'solicitação do paciente' : 'decisão profissional'}. Não é possível reabrir ou excluir por esta área.</p>}
          <details className="my-3"><summary className="min-h-11 cursor-pointer py-2 font-medium">Histórico do vínculo</summary>
            <ul className="space-y-2 text-sm">{link.events.map(item => <li key={item.kind}>{events[item.kind]} · <time dateTime={item.created_at}>{new Date(item.created_at).toLocaleString('pt-BR', { timeZone: 'America/Sao_Paulo' })}</time> (Brasília)</li>)}</ul>
          </details>
          <div className="flex flex-wrap gap-2">
            {audience === 'professional' && (link.status === 'active' || link.status === 'closed') && <Button asChild variant="outline"><a href={`/profissional/pacientes/${link.id}/prontuario`}>Abrir prontuário em desenvolvimento</a></Button>}
            {audience === 'professional' && link.status === 'pending' && <Button disabled={busy} onClick={() => setConfirm({ id: link.id, action: 'accept' })}>Analisar aceite</Button>}
            {audience === 'professional' && link.status === 'active' && <Button variant="outline" disabled={busy} onClick={() => { setReason(link.closure_requested_at ? 'patient_request' : 'professional_decision'); setConfirm({ id: link.id, action: 'close' }) }}>Encerrar acompanhamento</Button>}
            {audience === 'patient' && link.status === 'active' && !link.closure_requested_at && <Button variant="outline" disabled={busy} onClick={() => setConfirm({ id: link.id, action: 'request-closure' })}>Solicitar encerramento</Button>}
            {audience === 'patient' && link.status === 'pending' && <Button variant="outline" disabled={busy} onClick={() => setConfirm({ id: link.id, action: 'withdraw' })}>Retirar solicitação</Button>}
          </div>
          {confirm?.id === link.id && <form className="mt-4 space-y-3 rounded-lg border border-border p-4" onSubmit={event => {
            event.preventDefault()
            const path = confirm.action === 'request-closure' || confirm.action === 'withdraw' ? `/api/v1/me/care-relationships/${link.id}/${confirm.action}/` as const
              : `/api/v1/me/professional/care-relationships/${link.id}/${confirm.action}/` as const
            void mutate(path, confirm.action === 'close' ? { reason } : {}, 'Operação registrada. Histórico do vínculo atualizado.')
          }}>
            <p className="text-sm">{confirm.action === 'accept' ? 'Confirme o aceite deste paciente. Isto não agenda consulta nem autoriza acesso ao histórico de outras profissionais.' : confirm.action === 'close' ? 'Confirme o encerramento do vínculo. O histórico será preservado; isto não cancela nem conclui consultas.' : confirm.action === 'withdraw' ? 'Sua solicitação será retirada e não poderá mais ser aceita. O histórico será preservado. Nova solicitação para a mesma profissional ainda não está disponível.' : 'Seu pedido será registrado para a profissional concluir o encerramento. Não cancela consultas automaticamente.'}</p>
            {confirm.action === 'close' && <label className="block" htmlFor={`care-reason-${link.id}`}>Motivo do encerramento
              <select id={`care-reason-${link.id}`} className={inputClass} value={reason} onChange={event => setReason(event.target.value)} disabled={busy}>
                <option value="professional_decision">Decisão profissional</option>
                {link.closure_requested_at && <option value="patient_request">Solicitação do paciente</option>}
              </select>
            </label>}
            <div className="flex flex-wrap gap-2"><Button type="submit" disabled={busy}>{busy ? 'Registrando…' : 'Confirmar operação'}</Button><Button type="button" variant="outline" disabled={busy} onClick={() => setConfirm(null)}>Voltar sem confirmar</Button></div>
          </form>}
        </li>)}
      </ul>
      <nav aria-label="Páginas de vínculos" className="flex flex-wrap items-center gap-3">
        <Button variant="outline" disabled={busy || page === 1} onClick={() => { setConfirm(null); setPage(value => value - 1) }}>Anterior</Button>
        <span>Página {page}</span>
        <Button variant="outline" disabled={busy || !records.next} onClick={() => { setConfirm(null); setPage(value => value + 1) }}>Próxima</Button>
      </nav>
    </>}
  </section>
}
