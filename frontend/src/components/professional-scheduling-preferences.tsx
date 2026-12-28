'use client'

import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import { ReloadButton } from '@/components/reload-button'
import { requestSession, responseError } from '@/lib/session-api'

type Preferences = {
  session_duration_minutes: number | null
  break_minutes: number | null
  revision: number
}

export function ProfessionalSchedulingPreferences({ suspended, onSaved }: { suspended: boolean; onSaved?: () => void }) {
  const [preferences, setPreferences] = useState<Preferences | null>(null)
  const [duration, setDuration] = useState('')
  const [interval, setInterval] = useState('')
  const [loadError, setLoadError] = useState('')
  const [saveError, setSaveError] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const [conflict, setConflict] = useState(false)
  const mutation = useRef<AbortController | null>(null)

  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      try {
        const response = await fetch('/api/v1/me/professional/scheduling/', {
          cache: 'no-store', credentials: 'same-origin', signal: controller.signal,
        })
        if (!response.ok) throw new Error(await responseError(response))
        const data: Preferences = await response.json()
        if (!controller.signal.aborted) {
          setPreferences(data)
          setDuration(data.session_duration_minutes?.toString() ?? '')
          setInterval(data.break_minutes?.toString() ?? '')
        }
      } catch (error) {
        if (!controller.signal.aborted) setLoadError(error instanceof Error && !(error instanceof TypeError)
          ? error.message : 'Falha de conexão ao carregar suas preferências de agenda.')
      }
    }
    void load()
    return () => { controller.abort(); mutation.current?.abort() }
  }, [])

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!preferences || busy || suspended || conflict) return
    const controller = new AbortController()
    mutation.current = controller
    setBusy(true)
    setSaveError('')
    setMessage('')
    try {
      const response = await requestSession('/api/v1/me/professional/scheduling/', 'PATCH', {
        session_duration_minutes: Number(duration), break_minutes: Number(interval),
        revision: preferences.revision,
      }, controller.signal)
      if (!response.ok) {
        if (response.status === 409) setConflict(true)
        throw new Error(await responseError(response))
      }
      const updated: Preferences = await response.json()
      if (!controller.signal.aborted) {
        setPreferences(updated)
        setMessage('Preferências de agenda salvas. Confira a prévia do paciente: consulta e intervalo final precisam caber nas faixas configuradas.')
        onSaved?.()
      }
    } catch (error) {
      if (!controller.signal.aborted) setSaveError(error instanceof Error && !(error instanceof TypeError)
        ? error.message : 'Falha de conexão. Suas escolhas foram mantidas; tente novamente.')
    } finally { if (!controller.signal.aborted) setBusy(false) }
  }

  return <section className="mt-8 border-t border-border pt-6" aria-labelledby="scheduling-title">
    <h3 id="scheduling-title" className="!text-lg">Preferências de agenda</h3>
    <p id="scheduling-help" className="text-sm !text-foreground">Escolha a duração dos atendimentos e o intervalo entre eles, em minutos inteiros. Não há valores definidos automaticamente. Salvar estas preferências não altera a aprovação do seu perfil nem abre horários para reserva.</p>
    {loadError ? <div role="alert"><p className="!text-destructive">{loadError}</p><ReloadButton /></div>
      : !preferences ? <p role="status">Carregando preferências de agenda…</p>
        : <form onSubmit={save} className="mt-5 space-y-4" aria-label="Configurar duração e intervalo" aria-busy={busy}>
          {preferences.revision === 0 && <p className="text-sm !text-foreground">Preferências ainda não configuradas.</p>}
          {suspended && <p className="text-sm !text-foreground">A edição está bloqueada enquanto o perfil estiver suspenso.</p>}
          {saveError && <p id="scheduling-error" role="alert" className="!text-destructive">{saveError}</p>}
          {message && <p role="status" className="!text-foreground">{message}</p>}
          {conflict && <div><p className="text-sm !text-foreground">Anote suas escolhas antes de recarregar para obter a versão atual.</p><ReloadButton /></div>}
          <fieldset disabled={busy || suspended || conflict} className="space-y-4" aria-describedby={`scheduling-help${saveError ? ' scheduling-error' : ''}`}>
            <legend className="sr-only">Tempos dos atendimentos</legend>
            <div className="grid gap-4 sm:grid-cols-2">
              <label htmlFor="session-duration" className="block text-sm font-medium">Duração do atendimento (50 a 60 min)
                <input id="session-duration" name="session_duration_minutes" type="number" min={50} max={60} step={1} required value={duration} onChange={event => { setDuration(event.target.value); setMessage('') }} className="mt-2 block min-h-11 w-full rounded-md border border-input bg-white px-3 py-2" />
              </label>
              <label htmlFor="session-break" className="block text-sm font-medium">Intervalo entre atendimentos (15 a 30 min)
                <input id="session-break" name="break_minutes" type="number" min={15} max={30} step={1} required value={interval} onChange={event => { setInterval(event.target.value); setMessage('') }} className="mt-2 block min-h-11 w-full rounded-md border border-input bg-white px-3 py-2" />
              </label>
            </div>
            <Button type="submit" className="min-h-11">{busy ? 'Salvando…' : 'Salvar preferências de agenda'}</Button>
          </fieldset>
        </form>}
  </section>
}
