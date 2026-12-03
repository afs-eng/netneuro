'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { ReloadButton } from '@/components/reload-button'
import { requestSession, responseError } from '@/lib/session-api'

type Window = { start: string; end: string }
type WeeklyWindow = Window & { weekday: number }
type Exception = { date: string; windows: Window[] }
type Schedule = { revision: number; weekly: WeeklyWindow[]; exceptions: Exception[] }

const weekdays = ['Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo']
const inputClass = 'mt-1 block min-h-11 w-full min-w-0 rounded-md border border-input bg-white px-3 py-2'

function WindowInputs({ value, prefix, label, onChange, onRemove }: {
  value: Window; prefix: string; label: string
  onChange: (value: Window) => void; onRemove: () => void
}) {
  return <div className="grid items-end gap-3 rounded-md border border-border p-3 sm:grid-cols-[1fr_1fr_auto]">
    <label htmlFor={`${prefix}-start`} className="min-w-0 text-sm">Início
      <input id={`${prefix}-start`} type="time" step={60} required value={value.start} className={inputClass} aria-label={`Início — ${label}`} onChange={event => onChange({ ...value, start: event.target.value })} />
    </label>
    <label htmlFor={`${prefix}-end`} className="min-w-0 text-sm">Fim, incluindo intervalo
      <input id={`${prefix}-end`} type="time" step={60} required value={value.end} className={inputClass} aria-label={`Fim, incluindo intervalo — ${label}`} onChange={event => onChange({ ...value, end: event.target.value })} />
    </label>
    <Button type="button" variant="outline" className="min-h-11" aria-label={`Remover faixa — ${label}`} onClick={onRemove}>Remover faixa</Button>
  </div>
}

function ExceptionInputs({ value, index, onChange, onRemove }: {
  value: Exception; index: number
  onChange: (value: Exception) => void; onRemove: () => void
}) {
  function changeWindow(windowIndex: number, window: Window | null) {
    onChange({ ...value, windows: window === null
      ? value.windows.filter((_, i) => i !== windowIndex)
      : value.windows.map((item, i) => i === windowIndex ? window : item) })
  }

  return <fieldset className="min-w-0 space-y-3 rounded-lg border border-border p-4">
    <legend className="px-1 text-sm font-semibold">Exceção {index + 1}</legend>
    <label htmlFor={`exception-${index}-date`} className="block text-sm">Data
      <input id={`exception-${index}-date`} type="date" required value={value.date}
        className={inputClass} onChange={event => onChange({ ...value, date: event.target.value })} />
    </label>
    {value.windows.length === 0 && <p className="text-sm font-semibold !text-foreground">Dia inteiro bloqueado.</p>}
    {value.windows.map((window, windowIndex) => <WindowInputs key={windowIndex}
      value={window} prefix={`exception-${index}-${windowIndex}`}
      label={`exceção ${index + 1}, faixa ${windowIndex + 1}`}
      onChange={updated => changeWindow(windowIndex, updated)}
      onRemove={() => changeWindow(windowIndex, null)} />)}
    <div className="flex flex-wrap gap-3">
      <Button type="button" variant="outline" className="min-h-11"
        disabled={value.windows.length >= 4} aria-label={`Adicionar faixa especial — exceção ${index + 1}`}
        onClick={() => onChange({ ...value, windows: [...value.windows, { start: '', end: '' }] })}>
        Adicionar faixa especial
      </Button>
      <Button type="button" variant="outline" className="min-h-11"
        aria-label={`Remover exceção ${index + 1}`} onClick={onRemove}>Remover exceção</Button>
    </div>
  </fieldset>
}

export function ProfessionalAvailabilityEditor({ suspended }: { suspended: boolean }) {
  const [schedule, setSchedule] = useState<Schedule | null>(null)
  const [loadError, setLoadError] = useState('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [conflict, setConflict] = useState(false)
  const mutation = useRef<AbortController | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      try {
        const response = await fetch('/api/v1/me/professional/availability/', {
          cache: 'no-store', credentials: 'same-origin', signal: controller.signal,
        })
        if (!response.ok) throw new Error(await responseError(response))
        const data: Schedule = await response.json()
        if (!controller.signal.aborted) setSchedule(data)
      } catch (error) {
        if (!controller.signal.aborted) setLoadError(error instanceof Error && !(error instanceof TypeError)
          ? error.message : 'Falha de conexão ao carregar sua disponibilidade.')
      }
    }
    void load()
    return () => { controller.abort(); mutation.current?.abort() }
  }, [])

  function edit(update: (current: Schedule) => Schedule) {
    setSchedule(current => current ? update(current) : current)
    setMessage('')
  }

  function changeWeekly(index: number, value: Window | null) {
    edit(current => ({ ...current, weekly: value === null
      ? current.weekly.filter((_, i) => i !== index)
      : current.weekly.map((item, i) => i === index ? { ...item, ...value } : item) }))
  }

  function changeException(index: number, value: Exception | null) {
    edit(current => ({ ...current, exceptions: value === null
      ? current.exceptions.filter((_, i) => i !== index)
      : current.exceptions.map((item, i) => i === index ? value : item) }))
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!schedule || busy || suspended || conflict) return
    const controller = new AbortController()
    mutation.current = controller
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const response = await requestSession('/api/v1/me/professional/availability/', 'PATCH', schedule, controller.signal)
      if (!response.ok) {
        if (response.status === 409) setConflict(true)
        throw new Error(await responseError(response))
      }
      const updated: Schedule = await response.json()
      if (!controller.signal.aborted) {
        setSchedule(updated)
        setMessage('Disponibilidade salva. O perfil aprovado mostra os horários conforme sua duração e intervalo. Reservas ainda não estão disponíveis.')
      }
    } catch (error) {
      if (!controller.signal.aborted) setError(error instanceof Error && !(error instanceof TypeError)
        ? error.message : 'Falha de conexão. Suas alterações foram mantidas; tente novamente.')
    } finally { if (!controller.signal.aborted) setBusy(false) }
  }

  return <section className="mt-8 border-t border-border pt-6" aria-labelledby="availability-title">
    <h3 id="availability-title" className="!text-lg">Minha disponibilidade</h3>
    <p id="availability-help" className="text-sm !text-foreground">Horário de Brasília. Defina a rotina semanal e substitua dias específicos quando precisar. Cada faixa deve comportar a consulta e seu intervalo; faixas curtas não geram horários. A agenda só aparece ao público com perfil aprovado e duração/intervalo configurados.</p>
    {loadError ? <div role="alert"><p className="!text-destructive">{loadError}</p><ReloadButton /></div>
      : !schedule ? <p role="status">Carregando disponibilidade…</p>
        : <form onSubmit={save} className="mt-5 space-y-5" aria-label="Configurar disponibilidade" aria-busy={busy}>
          {suspended && <p className="text-sm !text-foreground">Edição bloqueada enquanto o perfil estiver suspenso.</p>}
          {error && <p id="availability-error" role="alert" className="!text-destructive">{error}</p>}
          {message && <p role="status" className="!text-foreground">{message}</p>}
          {conflict && <div><p className="text-sm !text-foreground">Anote as alterações que deseja preservar antes de recarregar a versão atual.</p><ReloadButton /></div>}
          <fieldset disabled={busy || suspended} className="min-w-0 space-y-5" aria-describedby={`availability-help${error ? ' availability-error' : ''}`}>
            <legend className="font-semibold">Rotina semanal</legend>
            {weekdays.map((day, weekday) => {
              const windows = schedule.weekly.map((window, index) => ({ window, index }))
                .filter(item => item.window.weekday === weekday)
              return <fieldset key={day} className="min-w-0 space-y-3 rounded-lg border border-border p-4">
                <legend className="px-1 text-sm font-semibold">{day}</legend>
                {windows.length === 0 && <p className="text-sm !text-foreground">Sem disponibilidade semanal.</p>}
                {windows.map(({ window, index }, position) => <WindowInputs key={index}
                  value={window} prefix={`weekly-${index}`} label={`${day}, faixa ${position + 1}`}
                  onChange={value => changeWeekly(index, value)}
                  onRemove={() => changeWeekly(index, null)} />)}
                <Button type="button" variant="outline" className="min-h-11"
                  disabled={windows.length >= 4} aria-label={`Adicionar faixa — ${day}`}
                  onClick={() => edit(current => ({ ...current,
                    weekly: [...current.weekly, { weekday, start: '', end: '' }] }))}>
                  Adicionar faixa
                </Button>
              </fieldset>
            })}
            <fieldset className="min-w-0 space-y-4">
              <legend className="font-semibold">Exceções por data</legend>
              <p className="text-sm !text-foreground">Uma exceção substitui todas as faixas da rotina naquele dia. Sem faixas, o dia inteiro fica bloqueado. Para um dia especial de atendimento, adicione as faixas desejadas. Remover uma exceção restaura a rotina semanal. Nada é alterado até salvar.</p>
              {schedule.exceptions.length === 0 && <p className="text-sm !text-foreground">Nenhuma exceção configurada.</p>}
              {schedule.exceptions.map((exception, index) => <ExceptionInputs key={index}
                value={exception} index={index} onChange={value => changeException(index, value)}
                onRemove={() => changeException(index, null)} />)}
              <Button type="button" variant="outline" className="min-h-11"
                disabled={schedule.exceptions.length >= 90}
                onClick={() => edit(current => ({ ...current,
                  exceptions: [...current.exceptions, { date: '', windows: [] }] }))}>
                Adicionar exceção por data
              </Button>
            </fieldset>
            <Button type="submit" className="min-h-11" disabled={conflict}>{busy ? 'Salvando…' : 'Salvar disponibilidade'}</Button>
          </fieldset>
        </form>}
  </section>
}
