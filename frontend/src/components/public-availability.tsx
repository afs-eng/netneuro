import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { ReloadButton } from '@/components/reload-button'
import { getPublicAvailability } from '@/lib/public-professionals'
import { addDays, brasiliaDate, monthRange } from '@/lib/public-calendar'
import { AvailabilityCalendar } from '@/components/availability-calendar'

export async function PublicAvailability({ professionalId, professionalName = 'profissional', start, compact = false }: {
  professionalId: number; professionalName?: string; start?: string; compact?: boolean
}) {
  const today = brasiliaDate()
  const validStart = start === undefined || (/^\d{4}-\d{2}-\d{2}$/.test(start) && Number.isFinite(Date.parse(start)) && new Date(start).toISOString().slice(0, 10) === start && start >= today && start <= addDays(today, 90))
  const range = monthRange(validStart && start ? start.slice(0, 7) : today.slice(0, 7), today)
  const availability = !validStart ? 'invalid-range' : await getPublicAvailability(professionalId, start ?? range.start, range.end)
  return <section id={compact ? `agenda-${professionalId}` : 'agenda'} aria-label={`Agenda da profissional ${professionalName}`} className="surface overflow-hidden">
    {!compact && <div className="bg-primary px-6 py-5 text-white"><h2 className="text-2xl font-bold">Agenda da profissional</h2><p className="mt-1 text-sm text-white/90">Encontre um momento para cuidar de você.</p></div>}
    <div className="p-5 sm:p-6">
      {compact && <h3 className="sr-only">Agenda da profissional</h3>}
      {availability === 'invalid-range' ? <p role="alert" className="text-sm text-destructive">Escolha uma data válida entre hoje e os próximos 90 dias.</p>
        : availability === null ? <div role="alert"><p className="text-sm text-destructive">Não foi possível carregar a agenda. Isso não significa que não há horários.</p><ReloadButton /></div>
          : <AvailabilityCalendar key={`${availability.start}:${availability.end}`} professionalId={professionalId} professionalName={professionalName} initial={availability} today={today} />}
      {!compact && <details className="mt-5 border-t border-border pt-4">
        <summary className="min-h-11 py-2 text-sm font-medium text-primary">Consultar a partir de uma data</summary>
        <form method="get" action={`/psicologas/${professionalId}#agenda`} className="mt-3 flex flex-wrap items-end gap-3">
          <label htmlFor="agenda-start" className="min-w-0 text-sm font-medium">Consultar a partir de
            <input id="agenda-start" name="start" type="date" min={today} max={addDays(today, 90)} required defaultValue={availability && availability !== 'invalid-range' ? availability.start : ''} className="mt-2 block min-h-11 w-full" />
          </label>
          <Button type="submit" variant="outline">Consultar dias</Button>
          <Link href={`/psicologas/${professionalId}#agenda`} className="inline-flex min-h-11 items-center text-sm underline">Voltar aos próximos dias</Link>
        </form>
      </details>}
    </div>
  </section>
}
