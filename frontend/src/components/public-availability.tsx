import Link from 'next/link'
import { Button } from '@/components/ui/button'
import { ReloadButton } from '@/components/reload-button'
import { getPublicAvailability } from '@/lib/public-professionals'

const dayFormat = new Intl.DateTimeFormat('pt-BR', {
  timeZone: 'America/Sao_Paulo', weekday: 'long', day: '2-digit', month: '2-digit',
})
const timeFormat = new Intl.DateTimeFormat('pt-BR', {
  timeZone: 'America/Sao_Paulo', hour: '2-digit', minute: '2-digit',
})

export async function PublicAvailability({ professionalId, start }: { professionalId: number; start?: string }) {
  const availability = await getPublicAvailability(professionalId, start)
  return <section id="agenda" aria-labelledby="public-agenda-title" className="mt-10 border-t border-border pt-6">
    <h2 id="public-agenda-title" className="!text-2xl">Agenda da profissional</h2>
    <p className="!text-foreground">Horário de Brasília. Consulte os dias e horários livres. Esta consulta é informativa: agendamento e pagamento ainda não estão disponíveis.</p>
    <form method="get" action={`/psicologas/${professionalId}#agenda`} className="my-5 flex flex-wrap items-end gap-3">
      <label htmlFor="agenda-start" className="text-sm font-medium">Consultar a partir de
        <input id="agenda-start" name="start" type="date" required defaultValue={availability && availability !== 'invalid-range' ? availability.start : ''} className="mt-2 block min-h-11 rounded-md border border-input bg-white px-3 py-2" />
      </label>
      <Button type="submit" variant="outline" className="min-h-11">Consultar dias</Button>
      <Link href={`/psicologas/${professionalId}#agenda`} className="inline-flex min-h-11 items-center text-sm underline">Voltar aos próximos dias</Link>
    </form>
    {availability === 'invalid-range' ? <p role="alert" className="!text-destructive">Escolha uma data válida entre hoje e os próximos 90 dias.</p>
      : availability === null ? <div role="alert"><p className="!text-destructive">Não foi possível carregar a agenda. Isso não significa que não há horários.</p><ReloadButton /></div>
        : <>
          {!availability.days.some(day => day.slots.length > 0) && <p role="status" className="rounded-md bg-secondary p-4 !text-foreground">Nenhum horário livre neste período. Consulte outras datas.</p>}
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            {availability.days.map(day => <article key={day.date} className="min-w-0 rounded-lg border border-border p-4">
              <h3 className="!text-base"><time dateTime={day.date}>{dayFormat.format(new Date(`${day.date}T12:00:00Z`))}</time></h3>
              {day.slots.length === 0 ? <p className="text-sm !text-foreground">Sem horários livres.</p>
                : <ul aria-label={`Horários de ${day.date}`} className="mt-3 flex flex-wrap gap-2">
                  {day.slots.map(slot => <li key={slot.starts_at} className="rounded-md bg-secondary px-3 py-2 text-sm !text-foreground">
                    <time dateTime={slot.starts_at}>{timeFormat.format(new Date(slot.starts_at))}</time>
                    {' – '}<time dateTime={slot.ends_at}>{timeFormat.format(new Date(slot.ends_at))}</time>
                  </li>)}
                </ul>}
            </article>)}
          </div>
          <p className="mt-4 text-sm !text-foreground">O intervalo entre atendimentos já é considerado no cálculo. Nenhum dado de outras pacientes é exibido.</p>
        </>}
  </section>
}
