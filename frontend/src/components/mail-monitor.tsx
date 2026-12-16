'use client'

import { useEffect, useState } from 'react'
import { Button } from '@/components/ui/button'
import { responseError } from '@/lib/session-api'

const labels = {
  queued: 'Na fila', working: 'Processando / nova tentativa', accepted: 'Aceito pelo provedor',
  rejected: 'Recusado pelo provedor', exhausted: 'Tentativas esgotadas',
  discarded: 'Descartado / substituído', stopped: 'Encerrado sem motivo registrado',
}
type Status = keyof typeof labels
type Result = {
  mail_enabled: boolean; page: number; pages: number; count: number
  counts: Record<Status, number>
  results: Array<{
    id: number; account_id: number; kind: string; status: Status
    created: string; due: string | null; accepted_at: string | null; attempts: number
  }>
}
const kinds: Record<string, string> = {
  verify: 'Confirmação de e-mail', reset: 'Recuperação de senha',
  payment_confirmed: 'Confirmação da consulta', reschedule: 'Remarcação', cancel: 'Cancelamento',
  late_cancellation_requested: 'Cancelamento em análise', reminder: 'Lembrete',
}
const field = 'mt-1 block min-h-11 w-full rounded-md border border-input bg-white px-3 py-2 text-base'

function date(value: string) {
  return new Date(value).toLocaleString('pt-BR', {
    dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Sao_Paulo',
  })
}

export function MailMonitorPanel() {
  const [filter, setFilter] = useState({ status: '', account: '', page: 1 })
  const [version, setVersion] = useState(0)
  const params = new URLSearchParams({ page: String(filter.page) })
  if (filter.status) params.set('status', filter.status)
  if (filter.account) params.set('account_id', filter.account)
  const url = `/api/v1/management/mail/?${params}`
  const [result, setResult] = useState<{ url: string; version: number; data?: Result; error?: string }>()

  useEffect(() => {
    const controller = new AbortController()
    fetch(url, { cache: 'no-store', signal: controller.signal }).then(async response => {
      if (response.status === 403) throw new Error('Acesso restrito. Sua conta precisa da permissão de monitoramento de e-mails. Saia para entrar com outra conta.')
      if (!response.ok) throw new Error(await responseError(response))
      return response.json() as Promise<Result>
    }).then(data => { if (!controller.signal.aborted) setResult({ url, version, data }) })
      .catch(cause => {
        if (!controller.signal.aborted) setResult({ url, version, error: cause instanceof Error && !(cause instanceof TypeError)
          ? cause.message : 'Falha de conexão. Tente atualizar novamente.' })
      })
    return () => controller.abort()
  }, [url, version])

  const current = result?.url === url && result.version === version ? result : undefined
  const data = current?.data
  function go(page: number) {
    setFilter({ ...filter, page })
    document.getElementById('main-content')?.focus()
  }

  return <section aria-label="Monitor operacional de e-mails" className="min-w-0 space-y-5">
    <div className="space-y-2 rounded-xl bg-secondary p-4 text-sm">
      <p><strong>Aceite não significa entrega.</strong> Este painel mostra o processamento interno. Entrega, rejeição posterior e abertura devem ser conferidas na Brevo.</p>
      <p>Somente leitura: não exibe destinatários, códigos, conteúdo ou dados clínicos e não permite reenviar mensagens. São registros atuais da fila; códigos usados são removidos. Horários de Brasília.</p>
      <p>Processando / nova tentativa inclui mensagens reservadas pelo processador. O horário previsto não garante envio; o serviço de homologação pode estar suspenso.</p>
    </div>
    <form key={`${filter.status}-${filter.account}`} className="flex flex-wrap items-end gap-3 rounded-xl border border-border bg-white p-4 text-sm font-medium"
      onSubmit={event => {
        event.preventDefault()
        const values = new FormData(event.currentTarget)
        setFilter({ status: String(values.get('status')), account: String(values.get('account')).trim(), page: 1 })
        setVersion(v => v + 1)
      }}>
      <label className="min-w-0 grow">Situação<select name="status" className={field} defaultValue={filter.status}>
        <option value="">Todas as situações</option>
        {Object.entries(labels).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
      </select></label>
      <label className="min-w-0 grow">ID da conta<input name="account" type="number" min={1} step={1} defaultValue={filter.account} className={field} /></label>
      <Button type="submit">Filtrar</Button>
      <Button type="button" variant="outline" onClick={() => { setFilter({ status: '', account: '', page: 1 }); setVersion(v => v + 1) }}>Limpar</Button>
      <Button type="button" variant="outline" onClick={() => setVersion(v => v + 1)}>Atualizar</Button>
    </form>
    {current?.error ? <p role="alert" className="rounded-xl border border-border bg-white p-5">{current.error}</p>
      : !data ? <p role="status">Carregando monitor de e-mails…</p> : <>
        {!data.mail_enabled && <p role="status" className="rounded-xl border border-border p-4">O envio está desativado neste ambiente. Os registros existentes permanecem disponíveis.</p>}
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3" aria-label="Totais por situação para a conta filtrada">
          {Object.entries(labels).map(([state, label]) => <div key={state} className="rounded-xl border border-border bg-white p-4">
            <p className="text-sm">{label}</p><p className="text-2xl font-semibold tabular-nums">{data.counts[state as Status]}</p>
          </div>)}
        </div>
        <h2 className="text-lg font-semibold">Mensagens · {data.count}</h2>
        {!data.count && <p role="status">Nenhuma mensagem encontrada neste filtro.</p>}
        <ul className="space-y-3">
          {data.results.map(row => <li key={row.id} className="min-w-0 space-y-3 rounded-xl border border-border bg-white p-5">
            <div className="flex flex-wrap justify-between gap-2">
              <h3 className="font-semibold">Mensagem #{row.id} · {kinds[row.kind] || 'Aviso operacional'}</h3>
              <span className="text-sm font-medium">{labels[row.status]}</span>
            </div>
            <dl className="grid gap-3 text-sm sm:grid-cols-2">
              <div><dt className="text-muted-foreground">Conta</dt><dd>#{row.account_id}</dd></div>
              <div><dt className="text-muted-foreground">Criada em</dt><dd>{date(row.created)}</dd></div>
              <div><dt className="text-muted-foreground">Tentativas iniciadas</dt><dd>{row.attempts}</dd></div>
              {row.due && <div><dt className="text-muted-foreground">Próximo processamento / fim da reserva técnica</dt><dd>{date(row.due)}</dd></div>}
              {row.accepted_at && <div><dt className="text-muted-foreground">Aceite pelo provedor</dt><dd>{date(row.accepted_at)}</dd></div>}
            </dl>
          </li>)}
        </ul>
        {data.pages > 1 && <nav aria-label="Paginação de e-mails" className="flex flex-wrap items-center justify-between gap-3">
          <Button variant="outline" disabled={data.page === 1} onClick={() => go(data.page - 1)}>Anterior</Button>
          <span className="text-sm">Página {data.page} de {data.pages}</span>
          <Button variant="outline" disabled={data.page === data.pages} onClick={() => go(data.page + 1)}>Próxima</Button>
        </nav>}
      </>}
  </section>
}
