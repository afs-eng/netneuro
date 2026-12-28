'use client'

import { useEffect, useState } from 'react'
import { Button } from '@/components/ui/button'
import { addDays, brasiliaDate } from '@/lib/public-calendar'
import { isPublicAvailability, type PublicAvailability } from '@/lib/public-professionals'

const timeFormat = new Intl.DateTimeFormat('pt-BR', {
  timeZone: 'America/Sao_Paulo', hour: '2-digit', minute: '2-digit',
})
type Preferences = { session_duration_minutes: number | null; break_minutes: number | null }

export function ProfessionalAvailabilityPreview({ professionalId, date, scheduleRevision, preferencesRevision }: {
  professionalId: number; date: string; scheduleRevision: number; preferencesRevision: number
}) {
  const [reload, setReload] = useState(0)
  const today = brasiliaDate()
  return <section className="mx-4 my-4 min-w-0 space-y-3 rounded-xl border border-border bg-secondary/40 p-4" aria-label="Horários oferecidos ao paciente">
    <h4 className="font-semibold">O que o paciente vê · {date.split('-').reverse().join('/')} · Brasília</h4>
    {date < today ? <p>Data passada: nenhum horário é oferecido para novas reservas.</p>
      : date > addDays(today, 90) ? <p>Data fora do período de 90 dias consultável pelo paciente.</p>
        : <PreviewContent key={`${professionalId}:${date}:${scheduleRevision}:${preferencesRevision}:${reload}`} professionalId={professionalId} date={date} />}
    <Button type="button" variant="outline" onClick={() => setReload(value => value + 1)}>Atualizar prévia do paciente</Button>
    <p className="text-sm">Faixa configurada não é consulta agendada. A prévia consulta a mesma API do catálogo; uma reserva posterior pode ocupar o horário.</p>
  </section>
}

function PreviewContent({ professionalId, date }: { professionalId: number; date: string }) {
  const [result, setResult] = useState<{ data: PublicAvailability; preferences: Preferences } | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    const controller = new AbortController()
    async function load() {
      try {
        const query = new URLSearchParams({ start: date, end: date })
        const [publicResponse, preferencesResponse] = await Promise.all([
          fetch(`/api/v1/professionals/${professionalId}/availability/?${query}`, {
            cache: 'no-store', credentials: 'omit', signal: controller.signal,
          }),
          fetch('/api/v1/me/professional/scheduling/', {
            cache: 'no-store', credentials: 'same-origin', signal: controller.signal,
          }),
        ])
        if (publicResponse.status === 404) throw new Error('Seu perfil não está publicado. Confira a situação do cadastro; salvar faixas não publica um perfil pendente ou suspenso.')
        if (!publicResponse.ok || !preferencesResponse.ok) throw new Error('Não foi possível conferir os horários atuais. Atualize a prévia; as faixas salvas não confirmam publicação.')
        const data: unknown = await publicResponse.json()
        const preferences: Preferences = await preferencesResponse.json()
        if (!isPublicAvailability(data) || data.start !== date || data.end !== date
          || data.days.length !== 1 || data.days[0].date !== date
          || !preferences || ![preferences.session_duration_minutes, preferences.break_minutes]
            .every(value => value === null || (Number.isInteger(value) && Number(value) > 0))) {
          throw new Error('Resposta inesperada ao conferir a agenda. Atualize a prévia.')
        }
        if (!controller.signal.aborted) setResult({ data, preferences })
      } catch (cause) {
        if (!controller.signal.aborted) setError(cause instanceof Error && !(cause instanceof TypeError)
          ? cause.message : 'Falha de conexão ao conferir a agenda. Atualize a prévia.')
      }
    }
    void load()
    return () => controller.abort()
  }, [professionalId, date])

  if (error) return <p role="alert">{error}</p>
  if (!result) return <p role="status">Conferindo horários publicados…</p>
  const { preferences, data } = result
  const slots = data.days[0].slots
  return <div className="space-y-3" aria-live="polite">
    {preferences.session_duration_minutes !== null && preferences.break_minutes !== null
      ? <p className="text-sm">Atendimento de {preferences.session_duration_minutes} min + intervalo final de {preferences.break_minutes} min: a faixa precisa comportar pelo menos <strong>{preferences.session_duration_minutes + preferences.break_minutes} minutos</strong>. Uma faixa de 1 hora não comporta essa configuração.</p>
      : <p>Configure a duração e o intervalo em “Duração dos atendimentos e intervalo” para oferecer horários.</p>}
    {slots.length ? <ul className="flex flex-wrap gap-2" aria-label="Horários livres publicados">{slots.map(slot => <li key={slot.starts_at} className="rounded-lg border border-border bg-white px-3 py-2 text-sm tabular-nums">
      {timeFormat.format(new Date(slot.starts_at))} – {timeFormat.format(new Date(slot.ends_at))}
    </li>)}</ul> : <p role="status"><strong>Nenhum horário disponível para pacientes nesta data.</strong> Confira se a faixa inclui consulta e intervalo final. Horários já passados, reservas e consultas existentes também deixam de aparecer.</p>}
  </div>
}
