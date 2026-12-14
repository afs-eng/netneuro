'use client'

import Link from 'next/link'
import { useCallback, useEffect, useRef, useState } from 'react'
import { BookingCheckout, openCheckout, PaymentReturn } from '@/components/booking-checkout'
import { Button } from '@/components/ui/button'
import { requestSession, responseError } from '@/lib/session-api'
import { addDays, brasiliaDate } from '@/lib/public-calendar'
import { isPublicAvailability, type PublicAvailability } from '@/lib/public-professionals'
import { consultationDate, consultationEvents, consultationStatuses, paymentStatuses, type BookingSelection, type Consultation, type ConsultationPage } from '@/lib/consultations'

export function ConsultationsWorkspace({ audience, selection }: {
  audience: 'patient' | 'professional'; selection?: BookingSelection
}) {
  const [records, setRecords] = useState<ConsultationPage | null>(null)
  const [page, setPage] = useState(1)
  const [reload, setReload] = useState(0)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [loadError, setLoadError] = useState('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const afterReturn = useCallback(() => setReload(value => value + 1), [])
  const [editing, setEditing] = useState<number | null>(null)
  const [confirm, setConfirm] = useState<{ row: Consultation; outcome?: string } | null>(null)
  const [now, setNow] = useState(0)
  const operation = useRef<AbortController | null>(null)
  const feedback = useRef<HTMLDivElement>(null)
  const selectedIsHeld = !!selection && !!records?.results.some(row =>
    row.professional_id === selection.professionalId
    && Date.parse(row.starts_at) === Date.parse(selection.startsAt)
    && (row.status === 'confirmed' || (row.status === 'reserved' && now < Date.parse(row.expires_at))))

  useEffect(() => {
    const tick = () => setNow(Date.now())
    tick()
    const timer = window.setInterval(tick, 1000)
    return () => { window.clearInterval(timer); operation.current?.abort() }
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    fetch(`/api/v1/me/consultations/?page=${page}`, {
      cache: 'no-store', credentials: 'same-origin', signal: controller.signal,
    }).then(async response => {
      if (response.status === 503) throw new Error('Agendamento de teste ainda não habilitado neste ambiente. Aguarde a configuração da homologação e do PayPal Sandbox.')
      if (!response.ok) throw new Error(await responseError(response))
      const data: ConsultationPage = await response.json()
      if (!controller.signal.aborted) { setRecords(data); setLoadError('') }
    }).catch(cause => {
      if (!controller.signal.aborted) setLoadError(cause instanceof Error && !(cause instanceof TypeError)
        ? cause.message : 'Não foi possível consultar as reservas. Tente novamente.')
    }).finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [page, reload])

  function refresh(targetPage = page) {
    setLoading(true); setLoadError(''); setRecords(null)
    setConfirm(null); setEditing(null); setPage(targetPage); setReload(value => value + 1)
  }

  async function mutate(path: Parameters<typeof requestSession>[0], data: Record<string, string | number>) {
    if (operation.current || loading) return
    const controller = new AbortController()
    operation.current = controller
    setBusy(true); setError(''); setMessage('')
    try {
      const response = await requestSession(path, 'POST', data, controller.signal)
      if (!response.ok) throw new Error(await responseError(response))
      if (!controller.signal.aborted) {
        setMessage('Operação registrada. Confira a situação atualizada abaixo. Reserva não é confirmação de consulta.')
        refresh()
      }
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof Error && !(cause instanceof TypeError)
        ? cause.message : 'Conexão interrompida. Recarregue para conferir o resultado antes de repetir.')
    } finally {
      if (operation.current === controller) operation.current = null
      if (!controller.signal.aborted) {
        setBusy(false)
        requestAnimationFrame(() => feedback.current?.focus())
      }
    }
  }

  if (audience === 'patient' && selection && !selectedIsHeld && !loadError && records) {
    return <BookingCheckout key={`${selection.professionalId}-${selection.startsAt}`} selection={selection} />
  }
  return <section className="my-6 min-w-0 space-y-5" aria-labelledby="consultations-title" aria-busy={loading || busy}>
    <h2 id="consultations-title" className="text-xl font-semibold">{audience === 'patient' ? 'Consultas e pagamentos' : 'Consultas dos meus pacientes'}</h2>
    {audience === 'patient' && <PaymentReturn onVerified={afterReturn} />}
    <p className="rounded-xl bg-secondary p-4 text-sm">PayPal Sandbox · Somente dados fictícios, sem dinheiro real. Atendimento por WhatsApp da profissional.</p>
    <div ref={feedback} tabIndex={-1}>{error && <p role="alert" className="!text-destructive">{error}</p>}{message && <p role="status">{message}</p>}</div>
    {loadError && <p role="alert" className="!text-destructive">{loadError}</p>}
    <Button variant="outline" disabled={busy || loading} onClick={() => refresh()}>Recarregar consultas</Button>
    {loading ? <p role="status">Carregando consultas…</p> : records && <>
      {!records.results.length && <p>Nenhuma consulta nesta conta.</p>}
      <ul className="space-y-4">{records.results.map(row => {
        const expired = row.status === 'expired' || (row.status === 'reserved' && now >= Date.parse(row.expires_at))
        return <li key={row.id} className="min-w-0 space-y-3 rounded-xl border border-border bg-white p-4">
          <h3 className="break-words font-semibold">{audience === 'patient' ? row.professional_name : row.patient_name}</h3>
          <p><time dateTime={row.starts_at}>{consultationDate(row.starts_at)}</time> · Brasília</p>
          <p className="font-semibold">{consultationStatuses[expired ? 'expired' : row.status]}</p>
          <p className="text-sm">{paymentStatuses[row.payment_status]}</p>
          {row.needs_review && <p role="status" className="text-sm">Requer análise administrativa. Não representa reembolso concluído ou decisão sobre falta.</p>}
          {row.status === 'reserved' && !expired && now > 0 && <p className="text-sm">Horário protegido por mais <strong className="tabular-nums">{new Date(Date.parse(row.expires_at) - now).toISOString().slice(14, 19)}</strong>. A consulta só será agendada após o pagamento.</p>}
          {audience === 'patient' && (expired || row.status === 'completed' || row.status === 'cancelled') && <Link className="inline-flex min-h-11 items-center underline" href={`/psicologas/${row.professional_id}`}>Agendar novamente</Link>}
          <div className="flex flex-wrap gap-2">
            {((row.status === 'reserved' && !expired) || row.status === 'confirmed') && <Button variant="outline" disabled={busy} onClick={() => { setEditing(null); setConfirm({ row }) }}>{row.status === 'reserved' ? 'Cancelar reserva' : 'Solicitar cancelamento'}</Button>}
            {audience === 'patient' && row.status === 'confirmed' && <Button variant="outline" disabled={busy || row.needs_review} onClick={() => { setConfirm(null); setEditing(row.id) }}>Remarcar consulta</Button>}
          </div>
          {audience === 'patient' && (row.status === 'reserved' || row.status === 'expired') && (!expired || row.paypal_checkout_started) && <PayPalCheckout key={`paypal-${row.id}-${row.revision}`} row={row} expired={expired} disabled={busy} onVerified={() => refresh()} />}
          {row.status === 'confirmed' && (audience === 'patient'
            ? <ConsultationContact key={`contact-${row.id}-${row.revision}`} id={row.id} disabled={busy || row.needs_review} />
            : <p className="text-sm">O paciente poderá consultar seu WhatsApp cadastrado no perfil privado enquanto a consulta estiver paga e confirmada, sem pendências e antes do fim previsto. A chamada é iniciada manualmente no WhatsApp; não há sala integrada nem confirmação automática de presença.</p>)}
          {audience === 'professional' && row.status === 'confirmed' && <fieldset disabled={busy || now < Date.parse(row.ends_at)} className="space-y-2">
            <legend className="text-sm font-medium">Registrar desfecho após o horário final</legend>
            <div className="flex flex-wrap gap-2">{[['completed', 'Atendimento realizado'], ['patient_absent', 'Paciente ausente'], ['professional_absent', 'Profissional ausente']].map(([outcome, label]) => <Button key={outcome} variant="outline" onClick={() => { setEditing(null); setConfirm({ row, outcome }) }}>{label}</Button>)}</div>
          </fieldset>}
          {confirm?.row.id === row.id && <form className="space-y-3 rounded-lg bg-secondary p-4" onSubmit={event => {
            event.preventDefault()
            void mutate(`/api/v1/me/consultations/${row.id}/${confirm.outcome ? 'outcome' : 'cancel'}/`, {
              revision: row.revision, ...(confirm.outcome ? { outcome: confirm.outcome } : {}),
            })
          }}>
            <p className="text-sm">{confirm.outcome ? 'Confirme o desfecho verdadeiro. Ausência não é atendimento realizado; não gera prontuário nem repasse automático.' : 'Confirme o pedido. Cancelamento tardio do paciente mantém a consulta até análise. Quando aplicável, será registrado pedido de reembolso, não devolução concluída.'}</p>
            <div className="flex flex-wrap gap-2"><Button disabled={busy} type="submit">Confirmar operação</Button><Button variant="outline" disabled={busy} onClick={() => setConfirm(null)} type="button">Voltar sem confirmar</Button></div>
          </form>}
          {editing === row.id && <ReschedulePicker row={row} busy={busy} onCancel={() => setEditing(null)} onSelect={starts_at => void mutate(`/api/v1/me/consultations/${row.id}/reschedule/`, { revision: row.revision, starts_at })} />}
          <details><summary className="min-h-11 cursor-pointer py-2 text-sm font-medium">Histórico operacional</summary><ul className="space-y-2 text-sm">{row.events.map((item, index) => <li key={`${item.revision}-${index}`}>{consultationEvents[item.kind] ?? 'Operação registrada'} · {consultationDate(item.created_at)} · horário {consultationDate(item.starts_at)}</li>)}</ul></details>
        </li>
      })}</ul>
      <nav className="flex flex-wrap items-center gap-3" aria-label="Páginas de consultas"><Button variant="outline" disabled={busy || page === 1} onClick={() => refresh(page - 1)}>Anterior</Button><span>Página {page}</span><Button variant="outline" disabled={busy || !records.next} onClick={() => refresh(page + 1)}>Próxima</Button></nav>
    </>}
  </section>
}

function PayPalCheckout({ row, expired, disabled, onVerified }: {
  row: Consultation; expired: boolean; disabled: boolean; onVerified: () => void
}) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const operation = useRef<AbortController | null>(null)
  const feedback = useRef<HTMLDivElement>(null)
  useEffect(() => () => operation.current?.abort(), [])

  async function act(action: 'checkout' | 'verify-payment') {
    if (operation.current) return
    const controller = new AbortController()
    operation.current = controller
    setBusy(true); setError('')
    try {
      if (action === 'checkout') return await openCheckout(row.id, controller.signal)
      const response = await requestSession(`/api/v1/me/consultations/${row.id}/${action}/`, 'POST', {}, controller.signal)
      if (response.status === 503) throw new Error('PayPal Sandbox não configurado ou temporariamente indisponível. Nenhum pagamento foi presumido; tente verificar antes de repetir.')
      if (!response.ok) throw new Error(await responseError(response))
      if (!controller.signal.aborted) onVerified()
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof Error && !(cause instanceof TypeError)
        ? cause.message : 'Falha de conexão. Verifique o pagamento antes de repetir.')
    } finally {
      operation.current = null
      if (!controller.signal.aborted) {
        setBusy(false)
        requestAnimationFrame(() => feedback.current?.focus())
      }
    }
  }

  return <section className="space-y-3 rounded-lg border border-border p-4" aria-label="Pagamento PayPal Sandbox" aria-busy={busy}>
    <p className="text-sm">Se já pagou, verifique o pagamento antes de tentar novamente.</p>
    <div className="flex flex-wrap gap-2">
      {!expired && <Button disabled={disabled || busy} onClick={() => void act('checkout')}>Retomar pagamento</Button>}
      {row.paypal_checkout_started && <Button variant="outline" disabled={disabled || busy} onClick={() => void act('verify-payment')}>Verificar pagamento</Button>}
    </div>
    <div ref={feedback} tabIndex={-1}>
      {error && <p role="alert">{error}</p>}
    </div>
  </section>
}

function ConsultationContact({ id, disabled }: { id: number; disabled: boolean }) {
  const [phone, setPhone] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const operation = useRef<AbortController | null>(null)
  const result = useRef<HTMLDivElement>(null)
  useEffect(() => () => operation.current?.abort(), [])

  async function reveal() {
    if (operation.current) return
    const controller = new AbortController()
    operation.current = controller
    setBusy(true); setError(''); setPhone('')
    try {
      const response = await requestSession(`/api/v1/me/consultations/${id}/contact/`, 'POST', {}, controller.signal)
      if (response.status === 503) throw new Error('Contato indisponível. A profissional precisa cadastrar o WhatsApp e o ambiente deve permitir agendamentos.')
      if (!response.ok) throw new Error(await responseError(response))
      const data: unknown = await response.json()
      if (!data || typeof data !== 'object' || !('phone' in data) || typeof data.phone !== 'string'
        || !/^\+[1-9][0-9]{7,14}$/.test(data.phone)) throw new Error('Contato indisponível. Recarregue a consulta.')
      if (!controller.signal.aborted) setPhone(data.phone)
    } catch (cause) {
      if (!controller.signal.aborted) setError(cause instanceof Error && !(cause instanceof TypeError)
        ? cause.message : 'Não foi possível consultar o contato. Tente novamente.')
    } finally {
      operation.current = null
      if (!controller.signal.aborted) {
        setBusy(false)
        requestAnimationFrame(() => result.current?.focus())
      }
    }
  }

  return <section className="space-y-2 rounded-lg bg-secondary p-4" aria-label="Contato externo para atendimento">
    <p className="text-sm">Ao abrir o WhatsApp, você sairá da plataforma e poderá compartilhar seu número com a profissional. Inicie a chamada de vídeo manualmente no horário combinado. Não envie documentos ou informações clínicas pela conversa. Abrir o contato não comprova presença nem conclui a consulta.</p>
    <Button type="button" variant="outline" disabled={disabled || busy} onClick={() => void reveal()}>{busy ? 'Consultando contato…' : 'Consultar WhatsApp da profissional'}</Button>
    <div ref={result} tabIndex={-1}>
      {error && <p role="alert">{error}</p>}
      {phone && !disabled && <a href={`https://wa.me/${phone.slice(1)}`} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer" className="inline-flex min-h-11 items-center break-all font-semibold underline">Abrir conversa no WhatsApp (nova aba)</a>}
    </div>
  </section>
}

function ReschedulePicker({ row, busy, onSelect, onCancel }: {
  row: Consultation; busy: boolean; onSelect: (startsAt: string) => void; onCancel: () => void
}) {
  const [date, setDate] = useState('')
  const [data, setData] = useState<PublicAvailability | null>(null)
  const [selected, setSelected] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!date) return
    const controller = new AbortController()
    fetch(`/api/v1/professionals/${row.professional_id}/availability/?${new URLSearchParams({ start: date, end: date })}`, {
      credentials: 'omit', cache: 'no-store', signal: controller.signal,
    }).then(async response => {
      if (!response.ok) throw new Error('Não foi possível carregar os horários.')
      const result: unknown = await response.json()
      if (!isPublicAvailability(result)) throw new Error('Agenda indisponível.')
      if (!controller.signal.aborted) setData(result)
    }).catch(cause => { if (!controller.signal.aborted) setError(cause instanceof Error ? cause.message : 'Falha na agenda.') })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [date, row.professional_id])
  return <form className="space-y-3 rounded-lg border border-border p-4" onSubmit={event => { event.preventDefault(); if (selected) onSelect(selected) }}>
    <p className="text-sm">A consulta original só será alterada depois de garantir o novo horário. Somente a mesma profissional, sem nova cobrança, com antecedência de 24 horas.</p>
    <label className="block text-sm">Nova data (Brasília)<input type="date" required value={date} min={brasiliaDate()} max={addDays(brasiliaDate(), 90)} disabled={busy} onChange={event => { setLoading(!!event.target.value); setError(''); setData(null); setSelected(''); setDate(event.target.value) }} className="mt-1 block min-h-11 w-full rounded-md border border-input bg-white p-2" /></label>
    {loading && <p role="status">Consultando horários…</p>}{error && <p role="alert">{error}</p>}
    {data && <label className="block text-sm">Novo horário<select required disabled={busy} value={selected} onChange={event => setSelected(event.target.value)} className="mt-1 block min-h-11 w-full rounded-md border border-input bg-white p-2"><option value="">Escolha um horário</option>{data.days.flatMap(day => day.slots).map(slot => <option key={slot.starts_at} value={slot.starts_at}>{consultationDate(slot.starts_at)}</option>)}</select></label>}
    {data && !data.days.some(day => day.slots.length) && <p role="status">Nenhum horário disponível nesta data.</p>}
    <div className="flex flex-wrap gap-2"><Button type="submit" disabled={busy || loading || !selected}>Confirmar remarcação</Button><Button variant="outline" type="button" disabled={busy} onClick={onCancel}>Voltar sem remarcar</Button></div>
  </form>
}
