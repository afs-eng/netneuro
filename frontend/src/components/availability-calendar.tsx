'use client'

import { useRef, useState, useEffect } from 'react'
import Link from 'next/link'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { isPublicAvailability, type PublicAvailability } from '@/lib/public-professionals'
import { addDays, monthCells, monthRange, shiftMonth } from '@/lib/public-calendar'

const monthFormat = new Intl.DateTimeFormat('pt-BR', { month: 'long', year: 'numeric', timeZone: 'America/Sao_Paulo' })
const dayFormat = new Intl.DateTimeFormat('pt-BR', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'America/Sao_Paulo' })
const timeFormat = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit', timeZone: 'America/Sao_Paulo' })

export function AvailabilityCalendar({ professionalId, professionalName, initial, today }: {
  professionalId: number; professionalName: string; initial: PublicAvailability; today: string
}) {
  const [data, setData] = useState(initial)
  const [selected, setSelected] = useState(initial.days.find(day => day.slots.length)?.date ?? null)
  const [pendingMonth, setPendingMonth] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [failedMonth, setFailedMonth] = useState<string | null>(null)
  const request = useRef<AbortController | null>(null)
  const month = data.start.slice(0, 7)
  const selectedDay = data.days.find(day => day.date === selected)
  const currentMonth = today.slice(0, 7)
  const lastMonth = addDays(today, 90).slice(0, 7)
  useEffect(() => () => request.current?.abort(), [])

  async function loadMonth(target: string) {
    if (target < currentMonth || target > lastMonth) return
    request.current?.abort()
    const controller = new AbortController()
    request.current = controller
    setPendingMonth(target)
    setError('')
    setFailedMonth(null)
    const range = monthRange(target, today)
    try {
      const response = await fetch(`/api/v1/professionals/${professionalId}/availability/?${new URLSearchParams(range)}`, {
        credentials: 'omit', cache: 'no-store', signal: controller.signal,
      })
      if (!response.ok) throw new Error('Não foi possível carregar a agenda. Tente novamente.')
      const result: unknown = await response.json()
      if (!isPublicAvailability(result) || result.start !== range.start || result.end !== range.end) {
        throw new Error('Não foi possível carregar a agenda. Tente novamente.')
      }
      if (controller.signal.aborted) return
      setData(result)
      setSelected(result.days.find(day => day.slots.length)?.date ?? null)
    } catch {
      if (!controller.signal.aborted) {
        setFailedMonth(target)
        setError('Não foi possível carregar a agenda. Os dados anteriores não confirmam a disponibilidade atual.')
      }
    } finally {
      if (!controller.signal.aborted) setPendingMonth(null)
    }
  }

  return <div aria-label={`Calendário de ${professionalName}`}>
    <div className="flex items-center justify-between gap-3 border-b border-border pb-4">
      <p className="text-sm font-semibold capitalize">{selected ? dayFormat.format(new Date(`${selected}T12:00:00Z`)) : 'Escolha uma data'}</p>
      <span className="shrink-0 text-xs text-muted-foreground">Agenda mensal</span>
    </div>
    <div className="mb-3 mt-4 flex items-center justify-between gap-3">
      <p aria-live="polite" className="font-bold capitalize">{monthFormat.format(new Date(`${month}-01T12:00:00Z`))}</p>
      <div className="flex gap-1">
        <Button size="icon" variant="ghost" aria-label={`Mês anterior — ${professionalName}`} disabled={!!pendingMonth || month <= currentMonth} onClick={() => loadMonth(shiftMonth(month, -1))}><ChevronLeft aria-hidden="true" /></Button>
        <Button size="icon" variant="ghost" aria-label={`Próximo mês — ${professionalName}`} disabled={!!pendingMonth || month >= lastMonth} onClick={() => loadMonth(shiftMonth(month, 1))}><ChevronRight aria-hidden="true" /></Button>
      </div>
    </div>
    {pendingMonth && <p role="status" className="mb-3 text-sm text-primary">Carregando horários…</p>}
    {error && <div role="alert" className="mb-3 rounded-md bg-secondary p-3 text-sm"><p>{error}</p><Button variant="link" onClick={() => loadMonth(failedMonth ?? month)}>Tentar novamente</Button></div>}
    <div className="calendar-grid" aria-label="Dias do mês" aria-busy={!!pendingMonth}>
      {['Domingo', 'Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado'].map(day => <span key={day} className="py-2 text-center text-xs font-bold text-muted-foreground" aria-label={day}>{day[0]}</span>)}
      {monthCells(month).map((date, index) => {
        if (!date) return <span key={`empty-${index}`} aria-hidden="true" />
        const day = data.days.find(item => item.date === date)
        const available = !!day?.slots.length
        return <button key={date} type="button" className="calendar-day" disabled={!available || !!pendingMonth || !!error}
          data-available={available} aria-pressed={date === selected}
          aria-label={`${dayFormat.format(new Date(`${date}T12:00:00Z`))} — ${available ? 'horários disponíveis' : day ? 'sem horários livres' : 'fora do período consultado'}`}
          onClick={() => setSelected(date)}>{Number(date.slice(-2))}</button>
      })}
    </div>
    <p className="my-3 text-xs text-muted-foreground"><span aria-hidden="true" className="mr-1 text-primary">●</span> Dias com horários disponíveis</p>
    <div className="border-t border-border pt-4" aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs"><strong className="text-sm">Horários{selected ? ` · ${selected.slice(8, 10)}/${selected.slice(5, 7)}` : ''}</strong><span className="text-muted-foreground">Horário de Brasília</span></div>
      {!pendingMonth && !error && (selectedDay?.slots.length ? <ul className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
        {selectedDay.slots.map(slot => <li key={slot.starts_at} className="rounded-lg bg-secondary text-center text-xs font-semibold tabular-nums text-primary">
          <Link href={`/conta/consultas?${new URLSearchParams({ profissional: String(professionalId), horario: slot.starts_at })}`} className="flex min-h-11 items-center justify-center rounded-lg px-2 py-2 hover:bg-primary/10" aria-label={`Escolher ${timeFormat.format(new Date(slot.starts_at))} com ${professionalName}`}>
            <time dateTime={slot.starts_at}>{timeFormat.format(new Date(slot.starts_at))}</time>{' – '}<time dateTime={slot.ends_at}>{timeFormat.format(new Date(slot.ends_at))}</time>
          </Link>
        </li>)}
      </ul> : <p role="status" className="mt-3 text-sm text-muted-foreground">Nenhum horário livre neste período. Consulte outro mês.</p>)}
      <p className="mt-4 text-xs leading-relaxed text-muted-foreground">Consulta de disponibilidade. Nenhum horário é reservado nesta etapa.</p>
    </div>
  </div>
}
