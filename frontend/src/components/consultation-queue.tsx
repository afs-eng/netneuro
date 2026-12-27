'use client'

import { useEffect, useState } from 'react'
import { Button } from '@/components/ui/button'
import { responseError } from '@/lib/session-api'

const categories = {
  payment_review: 'Pagamento em análise', refund_requested: 'Reembolso solicitado',
  absence: 'Ausência registrada', operational: 'Outra pendência operacional',
}
type Category = keyof typeof categories
type Page = { page: number; pages: number; count: number }
type Consultation = {
  id: number; patient_id: number; professional_id: number; category: Category
  starts_at: string; ends_at: string; expires_at: string; created_at: string
  status: string; payment_status: string; needs_review: boolean; receipt_review: boolean
  amount_cents: number; currency: string; revision: number
  asaas_financial_status?: string | null
  asaas_pending_reason?: string
  asaas_last_checked_at?: string | null
  asaas_last_check_result?: string | null
  asaas_last_check_source?: string | null
  asaas_check_attempts?: number | null
}
type Queue = Page & { counts: Record<Category, number>; bookings_enabled: boolean; results: Consultation[] }
type Detail = Consultation & {
  events: Page & { results: Array<{
    id: number; kind: string; revision: number; created_at: string
    starts_at: string; ends_at: string; actor_id: number | null
  }> }
  receipts: Page & { results: Array<{
    id: number; provider: string; amount_cents: number; currency: string; paid_at: string; result: string
  }> }
}
const statuses: Record<string, string> = {
  reserved: 'Reserva temporária', expired: 'Reserva expirada', confirmed: 'Confirmada',
  cancelled: 'Cancelada', completed: 'Realizada', patient_absent: 'Ausência do paciente',
  professional_absent: 'Ausência da profissional',
}
const payments: Record<string, string> = {
  not_configured: 'Sem recebimento confirmado', paid: 'Recebimento confirmado',
  review: 'Conciliação pendente', refund_requested: 'Reembolso solicitado — não executado',
}
const events: Record<string, string> = {
  reserved: 'Reserva criada', payment_confirmed: 'Pagamento confirmado', payment_review: 'Pagamento em análise',
  rescheduled_from: 'Horário anterior à remarcação', reschedule: 'Consulta remarcada', cancel: 'Consulta cancelada',
  late_cancellation_requested: 'Cancelamento tardio solicitado', completed: 'Realização registrada',
  patient_absent: 'Ausência do paciente', professional_absent: 'Ausência da profissional',
  asaas_review: 'Pix encaminhado à análise', asaas_refunded: 'Estorno Pix identificado',
}
const pixChecks: Record<string, string> = {
  pending: 'Aguardando pagamento — não é falha', received: 'Recebimento verificado',
  review: 'Recebimento em análise', refunded: 'Estorno identificado — histórico preservado',
  uncertain: 'Criação sem confirmação única — não gerar outra cobrança',
  unavailable: 'Verificação indisponível — requer nova tentativa de conciliação',
  divergent: 'Dados da cobrança divergentes — requer conciliação',
}
const pixSources: Record<string, string> = {
  manual: 'Verificação pelo paciente', webhook: 'Webhook', reconciliation: 'Conciliação operacional',
}
const panel = 'min-w-0 rounded-xl border border-border bg-white p-5'
const field = 'mt-1 block min-h-11 w-full rounded-md border border-input bg-white px-3 py-2 text-base'

function date(value: string) {
  return new Date(value).toLocaleString('pt-BR', {
    dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Sao_Paulo',
  })
}

function money(cents: number, currency: string) {
  return `${currency} ${(cents / 100).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

function Pagination({ data, go, label }: { data: Page; go: (page: number) => void; label: string }) {
  if (data.pages <= 1) return null
  return <nav aria-label={label} className="mt-4 flex flex-wrap items-center justify-between gap-3">
    <Button variant="outline" disabled={data.page === 1} onClick={() => go(data.page - 1)}>Anterior</Button>
    <span className="text-sm">Página {data.page} de {data.pages}</span>
    <Button variant="outline" disabled={data.page === data.pages} onClick={() => go(data.page + 1)}>Próxima</Button>
  </nav>
}

function Summary({ row }: { row: Consultation }) {
  return <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-2">
    <div><dt className="text-muted-foreground">Paciente · identificação técnica</dt><dd>#{row.patient_id}</dd></div>
    <div><dt className="text-muted-foreground">Profissional · identificação técnica</dt><dd>#{row.professional_id}</dd></div>
    <div><dt className="text-muted-foreground">Início / fim · Brasília</dt><dd>{date(row.starts_at)} — {date(row.ends_at)}</dd></div>
    <div><dt className="text-muted-foreground">Consulta</dt><dd>{statuses[row.status] || 'Situação não reconhecida'}</dd></div>
    <div><dt className="text-muted-foreground">Pagamento</dt><dd>{payments[row.payment_status] || 'Situação não reconhecida'}</dd></div>
    <div><dt className="text-muted-foreground">Valor contratado</dt><dd>{money(row.amount_cents, row.currency)}</dd></div>
    {row.receipt_review && <div><dt className="text-muted-foreground">Recebimentos</dt><dd>Existe recebimento em análise</dd></div>}
    {row.needs_review && <div><dt className="text-muted-foreground">Sinalização operacional</dt><dd>Análise solicitada</dd></div>}
    {row.asaas_financial_status && <>
      <div><dt className="text-muted-foreground">Pix · situação financeira</dt><dd>{row.asaas_financial_status === 'pending' ? 'Sem recebimento verificado' : pixChecks[row.asaas_financial_status] || 'Situação não reconhecida'}</dd></div>
      {row.asaas_pending_reason && <div><dt className="text-muted-foreground">Pix · motivo da pendência técnica</dt><dd>{pixChecks[row.asaas_pending_reason] || 'Requer conciliação'}</dd></div>}
      <div><dt className="text-muted-foreground">Pix · última verificação concluída</dt><dd>{row.asaas_last_checked_at ? date(row.asaas_last_checked_at) : 'Nenhuma verificação registrada'}</dd></div>
      {row.asaas_last_check_result && <div><dt className="text-muted-foreground">Pix · resultado da verificação</dt><dd>{pixChecks[row.asaas_last_check_result] || 'Resultado não reconhecido'}</dd></div>}
      <div><dt className="text-muted-foreground">Pix · tentativas iniciadas</dt><dd>{row.asaas_check_attempts ?? 0}{row.asaas_last_check_source ? ` · ${pixSources[row.asaas_last_check_source] || 'Origem não reconhecida'}` : ''}</dd></div>
    </>}
  </dl>
}

export function ConsultationQueuePanel() {
  const [filter, setFilter] = useState({ category: '', professional: '', consultation: '', page: 1 })
  const [selected, setSelected] = useState<number | null>(null)
  const [history, setHistory] = useState({ events: 1, receipts: 1 })
  const [version, setVersion] = useState(0)
  const params = new URLSearchParams({ page: String(filter.page) })
  if (filter.category) params.set('category', filter.category)
  if (filter.professional) params.set('professional_id', filter.professional)
  if (filter.consultation) params.set('consultation_id', filter.consultation)
  const base = '/api/v1/management/consultations/'
  const url = selected === null ? `${base}?${params}`
    : `${base}${selected}/?events_page=${history.events}&receipts_page=${history.receipts}`
  const [result, setResult] = useState<{ url: string; version: number; data?: Queue | Detail; error?: string }>()

  useEffect(() => {
    const controller = new AbortController()
    fetch(url, { cache: 'no-store', signal: controller.signal }).then(async response => {
      if (response.status === 403) throw new Error('Acesso restrito. Sua conta precisa da permissão de consultar pendências de consultas. Saia para entrar com outra conta.')
      if (response.status === 404) throw new Error('Consulta indisponível nesta fila. Ela pode não ter mais pendências. Volte à fila e atualize.')
      if (!response.ok) throw new Error(await responseError(response))
      return response.json() as Promise<Queue | Detail>
    }).then(data => { if (!controller.signal.aborted) setResult({ url, version, data }) })
      .catch(cause => {
        if (!controller.signal.aborted) setResult({ url, version, error: cause instanceof Error && !(cause instanceof TypeError)
          ? cause.message : 'Falha de conexão. Tente atualizar novamente.' })
      })
    return () => controller.abort()
  }, [url, version])

  function focus() { document.getElementById('main-content')?.focus() }
  function select(id: number | null) {
    setSelected(id); setHistory({ events: 1, receipts: 1 }); setVersion(v => v + 1); focus()
  }
  function historyPage(kind: 'events' | 'receipts', page: number) {
    setHistory({ ...history, [kind]: page }); focus()
  }
  const current = result?.url === url && result.version === version ? result : undefined
  const data = current?.data

  return <section aria-label="Fila operacional de consultas" className="min-w-0 space-y-5">
    <div className="space-y-2 rounded-xl bg-secondary p-4 text-sm">
      <p><strong>Somente consulta.</strong> Este painel não confirma pagamentos, não executa reembolsos e não altera consultas ou prontuários.</p>
      <p>Reembolso solicitado não significa dinheiro devolvido. Ausência registrada não decide cobrança ou repasse. Os pagamentos integrados continuam exclusivamente Sandbox.</p>
      <p>Exibe somente consultas sinalizadas com pendências, sem nomes de pacientes, contatos ou conteúdo clínico. Horários de Brasília.</p>
      <p>Falha técnica no Pix não significa estorno nem desfaz um recebimento. Criação sem confirmação exige conciliação, nunca nova cobrança. Aguardar pagamento, sem outra pendência, não inclui a consulta nesta fila.</p>
    </div>
    <div className="flex flex-wrap gap-3">
      {selected !== null && <Button variant="outline" onClick={() => select(null)}>← Voltar à fila</Button>}
      <Button variant="outline" onClick={() => setVersion(v => v + 1)}>Atualizar consultas</Button>
    </div>
    {selected === null && <form key={`${filter.category}-${filter.professional}-${filter.consultation}`} className={`${panel} flex flex-wrap items-end gap-3 text-sm font-medium`}
      onSubmit={event => {
        event.preventDefault()
        const values = new FormData(event.currentTarget)
        setFilter({ category: String(values.get('category')), professional: String(values.get('professional')).trim(), consultation: String(values.get('consultation')).trim(), page: 1 })
        setVersion(v => v + 1)
      }}>
      <label className="min-w-0 grow">Pendência<select name="category" defaultValue={filter.category} className={field}>
        <option value="">Todas as pendências</option>
        {Object.entries(categories).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
      </select></label>
      <label className="min-w-0 grow">ID da profissional<input name="professional" type="number" min={1} step={1} defaultValue={filter.professional} className={field} /></label>
      <label className="min-w-0 grow">ID da consulta<input name="consultation" type="number" min={1} step={1} defaultValue={filter.consultation} className={field} /></label>
      <Button type="submit">Filtrar consultas</Button>
      <Button type="button" variant="outline" onClick={() => { setFilter({ category: '', professional: '', consultation: '', page: 1 }); setVersion(v => v + 1) }}>Limpar filtros</Button>
    </form>}
    {current?.error ? <p role="alert" className={panel}>{current.error}</p>
      : !data ? <p role="status">Carregando pendências…</p> : 'counts' in data ? <>
        {!data.bookings_enabled && <p role="status" className={panel}>Novos agendamentos estão desativados neste ambiente. A consulta das pendências existentes permanece disponível.</p>}
        <div className="grid gap-3 sm:grid-cols-2" aria-label="Totais por categoria principal">
          {Object.entries(categories).map(([category, label]) => <div key={category} className={panel}>
            <p className="text-sm">{label}</p><p className="text-2xl font-semibold tabular-nums">{data.counts[category as Category]}</p>
          </div>)}
        </div>
        <p className="text-sm text-muted-foreground">Totais respeitam os IDs filtrados, antes do filtro de pendência. Uma consulta conta uma vez, priorizando pagamento em análise, reembolso, ausência e outras pendências.</p>
        <h2 className="text-lg font-semibold">Consultas pendentes · {data.count}</h2>
        {!data.count && <p role="status">Nenhuma consulta pendente encontrada neste filtro.</p>}
        <ul className="space-y-3">
          {data.results.map(row => <li key={row.id} className={panel}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h3 className="font-semibold">Consulta #{row.id} · {categories[row.category]}</h3>
              <Button variant="outline" onClick={() => select(row.id)} aria-label={`Ver pendência da consulta ${row.id}`}>Ver pendência</Button>
            </div>
            <Summary row={row} />
          </li>)}
        </ul>
        <Pagination data={data} label="Paginação das consultas" go={page => { setFilter({ ...filter, page }); focus() }} />
      </> : <>
        <section className={panel} aria-labelledby="pending-detail-title">
          <h2 id="pending-detail-title" className="text-xl font-semibold">Consulta #{data.id} · {categories[data.category]}</h2>
          <Summary row={data} />
          <p className="mt-4 text-sm text-muted-foreground">Criada em {date(data.created_at)} · versão {data.revision}. Os dados podem mudar; atualize antes de encaminhar o caso ao suporte.</p>
        </section>
        <section className={panel} aria-labelledby="pending-events-title">
          <h2 id="pending-events-title" className="text-lg font-semibold">Histórico operacional · {data.events.count}</h2>
          <p className="mt-2 text-sm text-muted-foreground">Do mais recente para o mais antigo; sem registros clínicos ou eventos de autorização de contato.</p>
          {!data.events.count && <p role="status" className="mt-3 text-sm">Nenhum evento operacional disponível.</p>}
          <ul className="mt-3 space-y-4 text-sm">
            {data.events.results.map(event => <li key={event.id} className="border-t border-border pt-3">
              <p className="font-semibold">{events[event.kind] || 'Evento operacional'}</p>
              <p>{date(event.created_at)} · versão {event.revision} · {event.actor_id === null ? 'Sistema' : `Conta #${event.actor_id}`}</p>
              <p>Horário registrado: {date(event.starts_at)} — {date(event.ends_at)}</p>
            </li>)}
          </ul>
          <Pagination data={data.events} label="Paginação do histórico operacional" go={page => historyPage('events', page)} />
        </section>
        <section className={panel} aria-labelledby="pending-receipts-title">
          <h2 id="pending-receipts-title" className="text-lg font-semibold">Recebimentos registrados · {data.receipts.count}</h2>
          <p className="mt-2 text-sm text-muted-foreground">Metadados internos; não são comprovante fiscal, reembolso ou repasse.</p>
          {!data.receipts.count && <p role="status" className="mt-3 text-sm">Nenhum recebimento registrado.</p>}
          <ul className="mt-3 space-y-4 text-sm">
            {data.receipts.results.map(receipt => <li key={receipt.id} className="break-words border-t border-border pt-3">
              <p className="font-semibold">Recebimento #{receipt.id} · {receipt.result === 'review' ? 'Em análise' : 'Confirmado'}</p>
              <p>{money(receipt.amount_cents, receipt.currency)} · {date(receipt.paid_at)}</p>
              <p>Provedor: {receipt.provider}</p>
            </li>)}
          </ul>
          <Pagination data={data.receipts} label="Paginação dos recebimentos" go={page => historyPage('receipts', page)} />
        </section>
      </>}
  </section>
}
