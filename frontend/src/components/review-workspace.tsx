'use client'

import { useEffect, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { requestSession, responseError } from '@/lib/session-api'
import { MailMonitorPanel } from '@/components/mail-monitor'
import { ConsultationQueuePanel } from '@/components/consultation-queue'
import { RemunerationPanel } from '@/components/remuneration-panel'

const path = '/api/v1/management/reviews/'
const input = 'mt-1 block min-h-11 w-full min-w-0 rounded-md border border-input bg-white px-3 py-2 text-base font-normal'
const panel = 'rounded-2xl border border-border bg-white p-5 sm:p-6'
const labels = { pending: 'Aguardando análise', approved: 'Aprovada', suspended: 'Suspensa' }
type Status = keyof typeof labels
const actions = { pending: 'Voltar para análise', approved: 'Aprovar e publicar', suspended: 'Suspender' }
const sources = { management: 'Gestão', admin: 'Django Admin', profile: 'Perfil profissional' }
type Page = { page: number; pages: number }
type Profile = {
  id: number; display_name: string; crp: string; status: Status; created_at: string; eligible_account: boolean
}
type Queue = Page & { count: number; counts: Record<Status, number>; results: Profile[] }
type Review = Page & Profile & {
  account_name: string; specialty: string; approach: string; bio: string; revision: number
  crp_verified_at: string | null; confirmed_visits: number; own_profile: boolean; can_decide: boolean
  history: Array<{
    revision: number; previous: Status | ''; status: Status; actor_id: number; source: keyof typeof sources
    created_at: string; reason: string; crp: string; verified_at: string | null
  }>
}

function date(value: string) {
  return new Date(value).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Sao_Paulo' })
}

function failure(cause: unknown) {
  return cause instanceof Error && !(cause instanceof TypeError) ? cause.message : 'Falha de conexão. Confira sua sessão e tente novamente.'
}

function Pagination({ data, go }: { data: Page; go: (page: number) => void }) {
  if (data.pages <= 1) return null
  return <div className="mt-5 flex flex-wrap items-center justify-between gap-2 text-sm">
    <Button variant="outline" disabled={data.page === 1} onClick={() => go(data.page - 1)}>Anterior</Button>
    <span>{data.page} de {data.pages}</span>
    <Button variant="outline" disabled={data.page === data.pages} onClick={() => go(data.page + 1)}>Próxima</Button>
  </div>
}

export function ReviewWorkspace({ section = 'reviews' }: { section?: 'reviews' | 'mail' | 'consultations' | 'finance' }) {
  const [session, setSession] = useState<{ id: number } | null | undefined>(undefined)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/v1/me/', { cache: 'no-store', signal: controller.signal }).then(async result => {
      if (result.status === 403) return null
      if (!result.ok) throw new Error(await responseError(result))
      return result.json()
    }).then(user => { if (!controller.signal.aborted) setSession(user) })
      .catch(cause => { if (!controller.signal.aborted) setError(failure(cause)) })
    return () => controller.abort()
  }, [])

  async function authenticate(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault()
    if (busy) return
    setBusy(true); setError('')
    try {
      const form = event && new FormData(event.currentTarget)
      const login = String(form?.get('login')).trim()
      const result = form ? await requestSession('/api/v1/auth/login/', 'POST', {
        [login.includes('@') ? 'email' : 'username']: login, password: String(form.get('password')),
      }) : await requestSession('/api/v1/auth/logout/', 'POST', {})
      if (!result.ok) throw new Error(await responseError(result))
      setSession(form ? await result.json() : null)
    } catch (cause) { setError(failure(cause)) }
    finally { setBusy(false) }
  }

  return <>
    {error && <p role="alert" className="mb-4 text-destructive">{error}</p>}
    {session === undefined ? error ? <Button onClick={() => window.location.reload()}>Recarregar</Button>
      : <p role="status">Consultando sessão…</p> : session === null ? (
      <form className={`${panel} mx-auto mt-6 max-w-md`} onSubmit={authenticate}>
        <h1 className="text-2xl font-semibold">Acesso à gestão</h1>
        <p className="mt-2 text-sm text-muted-foreground">Entre com a conta da equipe. Cada seção exige sua própria permissão.</p>
        <fieldset disabled={busy} className="mt-6 grid gap-4 text-sm font-medium">
          <label>Usuário ou e-mail<input className={input} autoComplete="username" name="login" required maxLength={254} /></label>
          <label>Senha<input className={input} autoComplete="current-password" name="password" type="password" required maxLength={128} /></label>
          <Button type="submit">{busy ? 'Entrando…' : 'Entrar na gestão'}</Button>
        </fieldset>
      </form>
    ) : <>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{section === 'mail' ? 'Monitor de e-mails' : section === 'finance' ? 'Financeiro' : section === 'consultations' ? 'Consultas com pendências' : 'Revisão profissional'}</h1>
        <Button variant="outline" disabled={busy} onClick={() => authenticate()}>Sair da conta</Button>
      </div>
      {section === 'finance' ? <RemunerationPanel key={session.id} management /> : section === 'mail' ? <MailMonitorPanel key={session.id} /> : section === 'consultations'
        ? <ConsultationQueuePanel key={session.id} /> : <Reviews key={session.id} />}
    </>}
  </>
}

function Reviews() {
  const [filter, setFilter] = useState({ status: 'pending', search: '', page: 1 })
  const [selected, setSelected] = useState<number | null>(null)
  const [historyPage, setHistoryPage] = useState(1)
  const [version, setVersion] = useState(0)
  const [notice, setNotice] = useState('')
  const params = new URLSearchParams({ search: filter.search, page: String(filter.page) })
  if (filter.status) params.set('status', filter.status)
  const url = selected ? `${path}${selected}/?page=${historyPage}` : `${path}?${params}`
  const [result, setResult] = useState<{ url: string; version: number; data?: Queue | Review; error?: string }>()

  useEffect(() => {
    const controller = new AbortController()
    fetch(url, { cache: 'no-store', signal: controller.signal }).then(async response => {
      if (response.status === 403) throw new Error('Acesso restrito à equipe autorizada. Saia da conta para entrar com outro usuário.')
      if (!response.ok) throw new Error(await responseError(response))
      return response.json()
    }).then(data => { if (!controller.signal.aborted) setResult({ url, version, data }) })
      .catch(cause => { if (!controller.signal.aborted) setResult({ url, version, error: failure(cause) }) })
    return () => controller.abort()
  }, [url, version])

  function navigate(id: number | null) {
    setSelected(id); setHistoryPage(1); setNotice(''); setVersion(v => v + 1)
    document.getElementById('main-content')?.focus()
  }

  const current = result?.url === url && result.version === version ? result : undefined
  const data = current?.data
  return <>
    {selected !== null && <Button variant="link" className="mb-3 px-0" onClick={() => navigate(null)}>← Voltar à fila</Button>}
    {notice && <p role="status" className="mb-4 rounded-lg bg-secondary p-4 font-medium">{notice}</p>}
    {current?.error ? <div className={panel}><p role="alert">{current.error}</p>
      <Button className="mt-4" onClick={() => navigate(selected)}>Recarregar</Button></div>
      : !data ? <p role="status">Carregando cadastros…</p> : 'history' in data ? (
        <ReviewPanel key={`${data.id}-${data.revision}`} data={data} go={setHistoryPage}
          reload={() => navigate(data.id)} saved={updated => {
            setHistoryPage(1)
            setResult({ url: `${path}${data.id}/?page=1`, version, data: updated })
            setNotice(`Decisão registrada. Situação: ${labels[updated.status]}.`)
            document.getElementById('main-content')?.focus()
          }} />
      ) : <>
        <div className="grid gap-3 sm:grid-cols-3" aria-label="Totais por situação">
          {(['pending', 'approved', 'suspended'] as const).map((status, i) => (
            <button key={status} aria-pressed={filter.status === status}
              onClick={() => setFilter({ status, search: '', page: 1 })}
              className="flex items-center justify-between gap-3 rounded-xl border border-border bg-white px-5 py-4 text-left text-sm font-medium aria-pressed:border-primary aria-pressed:bg-secondary aria-pressed:text-primary">
              {['Aguardando análise', 'Aprovadas', 'Suspensas'][i]}<span className="text-2xl font-semibold tabular-nums">{data.counts[status]}</span>
            </button>
          ))}
        </div>
        <section className={`${panel} mt-5`}>
          <form key={filter.search} className="flex flex-wrap items-end gap-3 text-sm font-medium" onSubmit={event => {
            event.preventDefault()
            const search = String(new FormData(event.currentTarget).get('search')).trim()
            setFilter({ ...filter, search, page: 1 }); setVersion(v => v + 1)
          }}>
            <label className="min-w-0 grow">Nome público ou CRP<input name="search" className={input} type="search" defaultValue={filter.search} maxLength={150} /></label>
            <Button type="submit">Buscar</Button>
            <Button type="button" variant="outline" onClick={() => setFilter({ status: '', search: '', page: 1 })}>Ver todas</Button>
          </form>
          <h2 className="mt-6 text-lg font-semibold">{filter.status ? labels[filter.status as Status] : 'Todas as situações'} · {data.count}</h2>
          {!data.count && <p role="status" className="mt-3 text-sm">Nenhum cadastro encontrado neste filtro.</p>}
          <ul className="mt-3 divide-y divide-border">
            {data.results.map(row => <li key={row.id} className="flex flex-wrap items-center justify-between gap-3 py-4">
              <div className="min-w-0 break-words"><h3 className="font-semibold">{row.display_name}</h3>
                <p className="mt-1 text-sm text-muted-foreground">CRP {row.crp} · {labels[row.status]} · Cadastro em {date(row.created_at)}</p>
                {!row.eligible_account && <p className="text-sm">Conta sem condições de publicação</p>}
              </div>
              <Button variant="outline" aria-label={`Abrir cadastro de ${row.display_name}`} onClick={() => navigate(row.id)}>Abrir cadastro</Button>
            </li>)}
          </ul>
          <Pagination data={data} go={page => setFilter({ ...filter, page })} />
        </section>
      </>}
  </>
}

function ReviewPanel({ data, saved, reload, go }: {
  data: Review; saved: (profile: Review) => void; reload: () => void; go: (page: number) => void
}) {
  const [status, setStatus] = useState<Status | ''>('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [stale, setStale] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!status || busy || stale) return
    const form = new FormData(event.currentTarget)
    setBusy(true); setError('')
    try {
      const response = await requestSession(`${path}${data.id}/`, 'POST', {
        revision: data.revision, status, reason: String(form.get('reason')).trim(),
        ...(status === 'approved' ? { checked_crp: String(form.get('crp')).trim() } : {}),
      })
      if (response.status === 409 || response.status === 403) setStale(true)
      if (!response.ok) throw new Error(await responseError(response))
      saved(await response.json())
    } catch (cause) { setError(failure(cause)) }
    finally { setBusy(false) }
  }

  return <div className="grid min-w-0 gap-5 lg:grid-cols-2">
    <section className={`${panel} min-w-0 break-words`}>
      <p className="text-sm font-medium text-primary">{labels[data.status]} · Versão {data.revision}</p>
      <h2 className="mt-2 text-xl font-semibold">{data.display_name}</h2>
      <dl className="mt-4 space-y-3 text-sm">
        {Object.entries({ 'Nome na conta': data.account_name, CRP: data.crp, Especialidade: data.specialty,
          Abordagem: data.approach, Apresentação: data.bio,
          'Última conferência manual do CRP': data.crp_verified_at ? date(data.crp_verified_at) : 'Sem registro',
        }).map(([key, value]) => <div key={key}><dt className="text-muted-foreground">{key}</dt><dd className="whitespace-pre-wrap font-medium">{value || 'Não informado'}</dd></div>)}
      </dl>
      {data.confirmed_visits > 0 && <p className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-950">Consultas confirmadas ainda não encerradas: {data.confirmed_visits}. Uma suspensão exige acompanhamento da equipe e não cancela essas consultas.</p>}
    </section>
    <section className={`${panel} min-w-0 space-y-4 text-sm`}>
      <h2 className="text-lg font-semibold">Decisão administrativa</h2>
      {!data.eligible_account && <p>Para aprovar, a conta precisa estar ativa e ter perfil profissional.</p>}
      {!data.can_decide ? <p>{data.own_profile ? 'Outra pessoa deve revisar seu cadastro.' : 'Seu acesso permite apenas consultar.'}</p> : (
        <form onSubmit={submit} aria-busy={busy}>
          <fieldset disabled={busy || stale} className="grid min-w-0 gap-4 font-medium">
            <label>Nova situação<select required className={input} value={status} onChange={e => { setStatus(e.target.value as Status); setError('') }}>
              <option value="">Escolha uma ação</option>
              {(Object.keys(actions) as Status[]).filter(key => key !== data.status).map(key => (
                <option key={key} value={key} disabled={key === 'approved' && !data.eligible_account}>{actions[key]}</option>
              ))}
            </select></label>
            {status === 'approved' && <>
              <p className="font-normal">Confira manualmente a inscrição e a situação ativa no Cadastro Nacional de Psicólogas(os) ou no conselho regional. Nos testes, use apenas dados fictícios.</p>
              <label>Digite o CRP conferido<input name="crp" autoComplete="off" maxLength={20} required className={input} /></label>
            </>}
            {status && <>
              <label>Justificativa<textarea name="reason" required maxLength={500} rows={3} className={input} aria-describedby="reason-tip" /></label>
              <p id="reason-tip" className="font-normal text-muted-foreground">Registre o motivo e a fonte da conferência, sem dados clínicos.</p>
              <label key={status} className="flex items-start gap-3 break-words"><input className="mt-0.5 size-4 shrink-0" type="checkbox" required />Confirmo a decisão: {actions[status].toLowerCase()} o perfil de {data.display_name}.</label>
              <Button type="submit" variant={status === 'suspended' ? 'destructive' : 'default'}>{busy ? 'Registrando…' : 'Registrar decisão'}</Button>
            </>}
          </fieldset>
        </form>
      )}
      {error && <p role="alert" className="text-destructive">{error}</p>}
      {stale && <Button variant="outline" onClick={reload}>Recarregar cadastro</Button>}
    </section>
    <section className={`${panel} min-w-0 break-words lg:col-span-2`}>
      <h2 className="text-lg font-semibold">Histórico de revisões</h2>
      <p className="mt-1 text-sm text-muted-foreground">Horário de Brasília. {data.history.length === 0 && 'Ainda não há revisões registradas.'}</p>
      <ol className="mt-3 divide-y divide-border text-sm">
        {data.history.map(item => <li key={item.revision} className="space-y-1 py-3">
          <p className="font-semibold">{item.previous && `${labels[item.previous]} → `}{labels[item.status]} · Versão {item.revision}</p>
          <p>{date(item.created_at)} · {sources[item.source]} · Conta #{item.actor_id} · CRP {item.crp}</p>
          <p className="whitespace-pre-wrap">{item.reason}</p>
        </li>)}
      </ol>
      <Pagination data={data} go={go} />
    </section>
  </div>
}
