'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { requestSession, responseError } from '@/lib/session-api'

type Guardian = { birth_date: string; created_at: string }
type Minor = {
  id: number; full_name: string; birth_date: string
  relationship: 'parent' | 'legal_guardian'; status: 'pending'; created_at: string
}
type MinorPage = { count: number; next: string | null; results: Minor[] }
type Account = { first_name: string; last_name: string; email: string }

const inputClass = 'mt-1 block min-h-11 w-full rounded-md border border-input bg-white px-3 py-2'
const dateLabel = (value: string) => value.split('-').reverse().join('/')

export function FamilyWorkspace({ account }: { account: Account }) {
  const [guardian, setGuardian] = useState<Guardian | null>(null)
  const [minors, setMinors] = useState<MinorPage | null>(null)
  const [page, setPage] = useState(1)
  const [reload, setReload] = useState(0)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const operation = useRef<AbortController | null>(null)

  useEffect(() => () => operation.current?.abort(), [])

  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      setLoading(true)
      setError('')
      setMinors(null)
      try {
        const options = { cache: 'no-store' as const, credentials: 'same-origin' as const, signal: controller.signal }
        const [profileResponse, minorsResponse] = await Promise.all([
          fetch('/api/v1/me/guardian/', options),
          fetch(`/api/v1/me/minors/?page=${page}`, options),
        ])
        if (!profileResponse.ok) throw new Error(await responseError(profileResponse))
        if (!minorsResponse.ok) throw new Error(await responseError(minorsResponse))
        const profile: { profile: Guardian | null } = await profileResponse.json()
        const records: MinorPage = await minorsResponse.json()
        if (!controller.signal.aborted) { setGuardian(profile.profile); setMinors(records) }
      } catch (cause) {
        if (!controller.signal.aborted) setError(cause instanceof Error && !(cause instanceof TypeError)
          ? cause.message : 'Não foi possível carregar os cadastros. Tente novamente.')
      } finally { if (!controller.signal.aborted) setLoading(false) }
    }
    void load()
    return () => controller.abort()
  }, [page, reload])

  async function submit(event: FormEvent<HTMLFormElement>, kind: 'guardian' | 'minor') {
    event.preventDefault()
    if (busy || operation.current) return
    const form = event.currentTarget
    const data = Object.fromEntries(new FormData(form).entries()) as Record<string, string>
    const controller = new AbortController()
    operation.current = controller
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const response = await requestSession(kind === 'guardian' ? '/api/v1/me/guardian/' : '/api/v1/me/minors/', 'POST', data, controller.signal)
      if (!response.ok) throw new Error(await responseError(response))
      if (!controller.signal.aborted) {
        form.reset()
        setMessage(kind === 'guardian' ? 'Dados de responsável cadastrados. Identidade ainda não verificada.'
          : 'Cadastro do menor salvo. Vínculo pendente de verificação; atendimento não liberado.')
        setPage(1)
        setReload(value => value + 1)
      }
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof Error && !(cause instanceof TypeError)
        ? cause.message : 'Falha de conexão. Recarregue a lista antes de repetir o cadastro para evitar duplicidade.')
    } finally {
      operation.current = null
      if (!controller.signal.aborted) setBusy(false)
    }
  }

  return <section className="my-6 space-y-5 border-t border-border pt-6" aria-labelledby="family-title" aria-busy={loading || busy}>
    <div>
      <h2 id="family-title" className="!text-xl">Menores sob minha responsabilidade</h2>
      <p className="mt-2 text-sm !text-foreground">Cadastros separados, com acompanhamento das pendências. Use apenas dados fictícios nesta fase.</p>
    </div>
    <div id="family-feedback">
      {error && <p role="alert" className="!text-destructive">{error}</p>}
      {message && <p role="status">{message}</p>}
    </div>
    {loading ? <p role="status">Carregando cadastros…</p> : !minors ? (
      <Button variant="outline" onClick={() => setReload(value => value + 1)}>Recarregar cadastros</Button>
    ) : <>
      <div className="rounded-xl border border-border p-4">
        <h3 className="font-semibold">1. Seus dados de responsável</h3>
        <p className="mt-2 break-words text-sm">{account.first_name} {account.last_name}<br />{account.email}</p>
        {guardian ? <>
          <p className="mt-2 text-sm">Nascimento: {dateLabel(guardian.birth_date)}</p>
          <p className="mt-2 text-sm">Dados autodeclarados. Identidade e responsabilidade ainda não verificadas.</p>
        </> : <form onSubmit={event => submit(event, 'guardian')} className="mt-4">
          <fieldset disabled={busy} className="space-y-4">
            <legend className="sr-only">Cadastro do responsável</legend>
            <label htmlFor="guardian-birth" className="block text-sm font-medium">Sua data de nascimento
              <input id="guardian-birth" name="birth_date" type="date" required className={inputClass} aria-describedby="guardian-help family-feedback" />
            </label>
            <p id="guardian-help" className="text-sm">Você deve ter 18 anos ou mais. Este cadastro não cria um prontuário para você e não comprova sua identidade.</p>
            <Button type="submit" className="min-h-11 w-full whitespace-normal">{busy ? 'Salvando…' : 'Cadastrar meus dados de responsável'}</Button>
          </fieldset>
        </form>}
      </div>
      {guardian && <div className="rounded-xl border border-border p-4">
        <h3 className="font-semibold">2. Cadastrar um menor</h3>
        <form onSubmit={event => submit(event, 'minor')} className="mt-4">
          <fieldset disabled={busy} className="space-y-4">
            <legend className="sr-only">Dados do menor e vínculo declarado</legend>
            <label htmlFor="minor-name" className="block text-sm font-medium">Nome completo do menor
              <input id="minor-name" name="full_name" autoComplete="off" maxLength={150} required className={inputClass} aria-describedby="minor-help family-feedback" />
            </label>
            <label htmlFor="minor-birth" className="block text-sm font-medium">Data de nascimento do menor
              <input id="minor-birth" name="birth_date" type="date" required className={inputClass} aria-describedby="minor-help family-feedback" />
            </label>
            <label htmlFor="minor-relationship" className="block text-sm font-medium">Seu vínculo declarado
              <select id="minor-relationship" name="relationship" required defaultValue="" className={inputClass} aria-describedby="minor-help family-feedback">
                <option value="" disabled>Selecione</option>
                <option value="parent">Mãe ou pai</option>
                <option value="legal_guardian">Responsável legal</option>
              </select>
            </label>
            <p id="minor-help" className="text-sm">O menor não terá login próprio. Declarar um vínculo não comprova responsabilidade legal nem substitui a autorização escrita de atendimento.</p>
            <Button type="submit" className="min-h-11 w-full">{busy ? 'Salvando…' : 'Cadastrar menor'}</Button>
          </fieldset>
        </form>
      </div>}
      <div>
        <h3 className="font-semibold">Cadastros e pendências</h3>
        {minors.results.length === 0 ? <p className="mt-3 text-sm">Nenhum cadastro de menor disponível nesta conta.</p> : <ul className="mt-3 space-y-3">
          {minors.results.map(minor => <li key={minor.id} className="rounded-xl border border-border p-4">
            <h4 className="break-words font-semibold">{minor.full_name}</h4>
            <p className="mt-2 text-sm">Nascimento: {dateLabel(minor.birth_date)}</p>
            <p className="text-sm">Vínculo declarado: {minor.relationship === 'parent' ? 'Mãe ou pai' : 'Responsável legal'}</p>
            <p className="mt-2 text-sm font-semibold">Pendente de verificação</p>
            <p className="mt-2 text-sm">Próximas etapas ainda não disponíveis: verificar identidade e responsabilidade, registrar autorização escrita e passar pela avaliação da profissional.</p>
            <p className="mt-2 text-sm">Atendimento e acesso clínico não liberados por este cadastro.</p>
          </li>)}
        </ul>}
        <nav aria-label="Páginas de cadastros de menores" className="mt-3 flex flex-wrap items-center gap-3">
          <Button variant="outline" disabled={page === 1 || busy} onClick={() => setPage(value => value - 1)}>Anterior</Button>
          <span className="text-sm">Página {page}</span>
          <Button variant="outline" disabled={!minors.next || busy} onClick={() => setPage(value => value + 1)}>Próxima</Button>
        </nav>
        <p className="mt-3 text-sm">Alteração de dados, inclusão de outro responsável e revisão documental ainda não estão disponíveis. Ao completar 18 anos, o cadastro deixa de aparecer aqui; seu histórico é preservado.</p>
      </div>
    </>}
  </section>
}
