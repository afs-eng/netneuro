'use client'

import { useEffect, useRef, useState } from 'react'
import { Button } from '@/components/ui/button'
import { requestSession, responseError } from '@/lib/session-api'
import { financeDate, money, paymentDate, reasonLabel, periodListQuery, type FinanceSummary, type Period, type PeriodFilters, type PeriodList, type Statement, type Totals } from '@/lib/remuneration'

const panel = 'rounded-xl border border-border bg-white p-4 sm:p-6'
const filterInput = 'mt-1 block min-h-11 w-full min-w-0 rounded-md border border-input bg-white px-3 py-2 text-base'
const failure = (cause: unknown) => cause instanceof Error && !(cause instanceof TypeError) ? cause.message : 'Falha de conexão. Atualize o extrato para conferir a situação antes de tentar novamente.'

function TotalsPanel({ totals, title }: { totals: Totals; title: string }) {
  return <section aria-label={title} className="space-y-2">
    <h3 className="font-semibold">{title}</h3>
    <dl className="grid gap-3 sm:grid-cols-2">
      <div className="rounded-lg bg-secondary/50 p-3"><dt>Sem impedimento na conferência</dt><dd className="font-semibold">{totals.included_count} atendimento(s) · {money(totals.included_cents)}</dd></div>
      <div className="rounded-lg border border-border p-3"><dt>Separados para revisão</dt><dd className="font-semibold">{totals.blocked_count} atendimento(s) · {money(totals.blocked_cents)}</dd></div>
    </dl>
  </section>
}

function PeriodInfo({ period }: { period: Period }) {
  return <div className="space-y-2 text-sm">
    <p><strong>{period.professional_name}</strong> · {period.closed_at ? 'Período encerrado' : 'Período aberto'}</p>
    <p>Ciclo: {period.start_inclusive ? 'a partir de' : 'após'} {financeDate(period.starts_at)} até {financeDate(period.ends_at)} (inclusive).</p>
    <p>Nota solicitada antes de {financeDate(period.invoice_deadline_at)}. Repasse previsto: {paymentDate(period.expected_payment_date)}, condicionado à nota aprovada e demais verificações. Não é pagamento confirmado; dias não úteis ainda exigem definição.</p>
    {period.closed_at && <p>Encerrado em {financeDate(period.closed_at)} · Brasília.</p>}
  </div>
}

function FilteredSummary({ data }: { data: FinanceSummary }) {
  return <section aria-label="Resumo financeiro filtrado" className={`${panel} space-y-4`}>
    <h3 className="font-semibold">Resumo de todos os períodos encontrados</h3>
    <p className="text-sm">Inclui todas as páginas do filtro aplicado. Lançamentos sem ciclo ficam fora deste resumo. Nenhum total representa saldo liberado.</p>
    <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">{[
      ['Períodos', data.period_count], ['Abertos', data.open_count],
      ['Encerrados', data.closed_count], ['Com revisão atual', data.review_period_count],
    ].map(([label, value]) => <div key={label} className="rounded-lg border border-border p-3"><dt className="text-sm">{label}</dt><dd className="text-xl font-semibold tabular-nums">{value}</dd></div>)}</dl>
    <p className="text-sm">“Com revisão atual” pode incluir períodos abertos e encerrados; não é uma categoria adicional para somar.</p>
    <TotalsPanel totals={data.current_totals} title="Conferência atual do filtro" />
    {data.closed_count > 0 && <TotalsPanel totals={data.historical_totals} title="Histórico dos fechamentos no filtro" />}
    {data.outside_closure_count > 0 && <p className="text-sm">{data.outside_closure_count} lançamento(s) após fechamento · {money(data.outside_closure_cents)}. Incluídos na conferência atual, não nos totais históricos fechados.</p>}
    {data.closed_without_snapshot_count > 0 && <p role="status">{data.closed_without_snapshot_count} período(s) encerrado(s) sem composição histórica. Seus valores não estão nos totais históricos acima; solicite revisão à gestão.</p>}
  </section>
}

export function RemunerationPanel({ management = false }: { management?: boolean }) {
  const [selection, setSelection] = useState<number | 'unallocated' | null>(null)
  const [page, setPage] = useState(1)
  const [listPage, setListPage] = useState(1)
  const [filters, setFilters] = useState<PeriodFilters>({ search: '', cycle: '', status: '' })
  const [version, setVersion] = useState(0)
  const [notice, setNotice] = useState('')
  const base = management ? '/api/v1/management/remuneration/' : '/api/v1/me/professional/remuneration/'
  const url = selection === null ? `${base}?${periodListQuery(filters, listPage, management)}` : `${base}${selection}/?page=${page}`
  const [result, setResult] = useState<{ url: string; version: number; data?: PeriodList | Statement; error?: string }>()

  useEffect(() => {
    const controller = new AbortController()
    fetch(url, { cache: 'no-store', credentials: 'same-origin', signal: controller.signal }).then(async response => {
      if (!response.ok) throw new Error(response.status === 403 ? 'Sessão expirada ou sem permissão financeira para esta seção.' : await responseError(response))
      return response.json()
    }).then(data => { if (!controller.signal.aborted) setResult({ url, version, data }) })
      .catch(cause => { if (!controller.signal.aborted) setResult({ url, version, error: failure(cause) }) })
    return () => controller.abort()
  }, [url, version])

  function navigate(value: typeof selection) {
    setSelection(value); setPage(1); setNotice('')
    document.getElementById('main-content')?.focus()
  }
  const current = result?.url === url && result.version === version ? result : undefined
  const data = current?.data
  return <section className="min-w-0 space-y-4" aria-label={management ? 'Fechamentos mensais' : 'Meu extrato financeiro'}>
    <h2 className="text-xl font-semibold">{management ? 'Fechamentos mensais' : 'Meu extrato financeiro'}</h2>
    <p className="text-sm"><strong>Valores não liberados.</strong> Fechamento é uma conferência: não aprova nota fiscal nem transfere dinheiro. Horários em Brasília. Pagamentos de teste não comprovam recebimento real.</p>
    {selection === null && <form className={`${panel} space-y-3`} aria-label="Filtrar períodos financeiros" key={`${filters.search}:${filters.cycle}:${filters.status}`} onSubmit={event => {
      event.preventDefault()
      const form = new FormData(event.currentTarget)
      const status = String(form.get('status') ?? '') as PeriodFilters['status']
      setFilters({ search: management ? String(form.get('search') ?? '').trim() : '', cycle: String(form.get('cycle') ?? ''), status })
      setListPage(1); setNotice(''); setVersion(value => value + 1)
    }}>
      <div className="grid gap-3 text-sm font-medium sm:grid-cols-2 lg:grid-cols-3">
        {management && <label>Profissional — nome público ou CRP<input className={filterInput} type="search" name="search" defaultValue={filters.search} maxLength={150} /></label>}
        <label>Ciclo do corte<input className={filterInput} type="month" name="cycle" min="2027-01" max="9999-12" defaultValue={filters.cycle} /></label>
        <label>Situação<select className={filterInput} name="status" defaultValue={filters.status}>
          <option value="">Todas</option><option value="open">Abertos</option><option value="closed">Encerrados</option><option value="review">Com revisão atual</option>
        </select></label>
      </div>
      <p className="text-sm">O ciclo corresponde ao mês do corte do dia 20, em Brasília, não ao mês-calendário completo.</p>
      <div className="flex flex-wrap gap-2"><Button type="submit">Aplicar filtros</Button><Button type="reset" variant="outline" onClick={() => {
        setFilters({ search: '', cycle: '', status: '' }); setListPage(1); setNotice(''); setVersion(value => value + 1)
      }}>Limpar filtros</Button></div>
      <p className="text-sm">Filtro aplicado: {filters.search ? `${filters.search} · ` : ''}{filters.cycle || 'todos os ciclos'} · {{ '': 'todas as situações', open: 'abertos', closed: 'encerrados', review: 'com revisão atual' }[filters.status]}.</p>
    </form>}
    <div className="flex flex-wrap gap-2">
      {selection !== null && <Button variant="outline" onClick={() => navigate(null)}>Voltar aos períodos</Button>}
      <Button variant="outline" onClick={() => setVersion(value => value + 1)}>Atualizar extrato</Button>
    </div>
    {notice && <p role="status">{notice}</p>}
    {current?.error ? <p role="alert" className={panel}>{current.error}</p> : !data ? <p role="status">Carregando extrato…</p>
      : 'period' in data ? <StatementPanel key={`${url}:${version}`} data={data} management={management} saved={() => {
        setNotice('Fechamento registrado. Valores continuam não liberados; pendências permanecem no ciclo original.')
        setVersion(value => value + 1)
        document.getElementById('main-content')?.focus()
      }} /> : <>
        {data.summary ? <FilteredSummary data={data.summary} /> : <p role="alert">Resumo indisponível nesta versão do backend. Atualize a integração antes de usar os totais.</p>}
        <div className={panel}>
        {!management && data.unallocated_count > 0 && <div className="mb-5 rounded-lg bg-secondary p-4">
          <p>{data.unallocated_count} lançamento(s) sem ciclo · {money(data.unallocated_cents)} em revisão, fora dos fechamentos e dos filtros acima.</p>
          <Button variant="link" onClick={() => navigate('unallocated')}>Ver lançamentos sem ciclo</Button>
        </div>}
        <h3 className="font-semibold">Períodos com lançamentos · {data.count}</h3>
        {!data.count && <p role="status" className="mt-3">Nenhum período encontrado para os filtros aplicados. Atendimentos concluídos geram lançamentos; não há saldo fictício nem criação automática de meses vazios.</p>}
        <ul className="divide-y divide-border">{data.results.map(period => <li key={period.id} className="space-y-3 py-4">
          <PeriodInfo period={period} />
          {period.has_current_review && <p className="text-sm font-semibold">Com pendência na conferência atual — consulte o extrato.</p>}
          {period.closure && <p className="text-sm">Conferido: {money(period.closure.included_cents)} · Em revisão no fechamento: {money(period.closure.blocked_cents)}</p>}
          <Button variant="outline" aria-label={`Abrir extrato de ${period.professional_name}, corte ${financeDate(period.ends_at)}`} onClick={() => navigate(period.id)}>Abrir extrato</Button>
        </li>)}</ul>
      </div></>}
    {data && data.pages > 1 && <nav aria-label="Páginas do extrato" className="flex flex-wrap items-center gap-3">
      <Button variant="outline" disabled={data.page === 1} onClick={() => selection === null ? setListPage(data.page - 1) : setPage(data.page - 1)}>Anterior</Button>
      <span>{data.page} de {data.pages}</span>
      <Button variant="outline" disabled={data.page === data.pages} onClick={() => selection === null ? setListPage(data.page + 1) : setPage(data.page + 1)}>Próxima</Button>
    </nav>}
  </section>
}

function StatementPanel({ data, management, saved }: { data: Statement; management: boolean; saved: () => void }) {
  const [checked, setChecked] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const mutation = useRef<AbortController | null>(null)
  useEffect(() => () => mutation.current?.abort(), [])
  async function close() {
    if (!checked || !data.period || !data.confirmation || mutation.current) return
    const controller = new AbortController()
    mutation.current = controller
    setBusy(true); setError('')
    try {
      const response = await requestSession(`/api/v1/management/remuneration/${data.period.id}/`, 'POST', { confirmation: data.confirmation }, controller.signal)
      if (!response.ok) throw new Error(await responseError(response))
      if (!controller.signal.aborted) saved()
    } catch (cause) { if (!controller.signal.aborted) { setError(failure(cause)); setChecked(false) } }
    finally { mutation.current = null; if (!controller.signal.aborted) setBusy(false) }
  }
  return <div className={`${panel} space-y-5`}>
    {data.period ? <PeriodInfo period={data.period} /> : <h3 className="font-semibold">Lançamentos sem ciclo — regularização pendente</h3>}
    {data.closure && <div className="space-y-2">
      <TotalsPanel totals={data.closure} title="Histórico preservado no fechamento" />
      <p className="text-sm">Registrado em {financeDate(data.closure.created_at)}{data.closure.actor_id !== undefined ? ` pela conta de gestão #${data.closure.actor_id}` : ''}. Alertas posteriores não reescrevem estes totais.</p>
    </div>}
    {data.period?.closed_at && !data.closure && <p role="status">Encerramento anterior sem demonstrativo detalhado. Solicite revisão à gestão; não é possível recriar o fechamento por esta tela.</p>}
    <TotalsPanel totals={data.current_totals} title={data.period?.closed_at ? 'Conferência atual — inclui registros posteriores' : 'Prévia atual — ainda não fechada'} />
    {data.outside_closure_count > 0 && <p role="status">{data.outside_closure_count} lançamento(s) registrado(s) após o fechamento original. Permanecem no ciclo original, em revisão, sem inclusão automática no total fechado.</p>}
    <h3 className="font-semibold">Atendimentos no extrato · {data.count}</h3>
    {!data.count && <p role="status">Nenhum lançamento neste período.</p>}
    <ul className="divide-y divide-border">{data.results.map(entry => <li key={entry.id} className="space-y-1 py-4 text-sm">
      <p className="font-semibold">Consulta #{entry.consultation_id} · {money(entry.amount_cents)}</p>
      <p>Término declarado: {financeDate(entry.ended_at)}. Registro: {financeDate(entry.recorded_at)}.</p>
      <p>Conferência atual: {reasonLabel(entry.current_reason)}.</p>
      {data.period?.closed_at && <p>{!data.closure ? 'Sem composição histórica disponível para este encerramento.' : entry.closing_state === 'outside' ? 'Fora do fechamento; regularização pendente.'
        : `No fechamento: ${entry.closing_state === 'included' ? 'incluído na conferência' : reasonLabel(entry.closing_reason ?? '')} · ${money(entry.closing_amount_cents ?? 0)}.`}</p>}
    </li>)}</ul>
    {management && data.can_close && data.confirmation && <div className="space-y-3 border-t border-border pt-5">
      <label className="flex min-h-11 items-start gap-3 text-sm"><input className="mt-1 size-5 shrink-0" type="checkbox" checked={checked} disabled={busy} onChange={event => setChecked(event.target.checked)} />
        Conferi o período e os totais: {data.current_totals.included_count} atendimento(s), {money(data.current_totals.included_cents)} sem impedimento; {data.current_totals.blocked_count} em revisão, {money(data.current_totals.blocked_cents)} separados no ciclo original. Entendo que encerrar não libera pagamento e não poderá ser desfeito por esta tela.
      </label>
      <Button disabled={!checked || busy} onClick={close}>{busy ? 'Registrando fechamento…' : 'Confirmar fechamento mensal'}</Button>
      {error && <p role="alert">{error} Atualize o extrato e confira novamente.</p>}
    </div>}
    {management && data.period && !data.period.closed_at && !data.can_close && <p>Fechamento disponível somente após o corte e com permissão financeira específica.</p>}
  </div>
}
