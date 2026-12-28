export type Totals = { included_count: number; included_cents: number; blocked_count: number; blocked_cents: number }
export type Closure = Totals & { id: number; created_at: string; actor_id?: number }
export type Period = {
  id: number; professional_id: number; professional_name: string
  starts_at: string; start_inclusive: boolean; ends_at: string; closed_at: string | null
  invoice_deadline_at: string; expected_payment_date: string; closure: Closure | null
}
export type Entry = {
  id: number; consultation_id: number; ended_at: string; recorded_at: string
  amount_cents: number; currency: string; current_reason: string
  closing_state: 'included' | 'blocked' | 'outside'; closing_reason: string | null
  closing_amount_cents: number | null
}
type Pagination = { page: number; pages: number; count: number }
export type PeriodList = Pagination & { results: Period[]; unallocated_count: number; unallocated_cents: number }
export type Statement = Pagination & {
  period: Period | null; closure: Closure | null; current_totals: Totals
  payment_state: 'not_released'; outside_closure_count: number; results: Entry[]
  can_close: boolean; confirmation?: string
}
export const money = (cents: number) => new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(cents / 100)
export const financeDate = (value: string) => new Intl.DateTimeFormat('pt-BR', {
  timeZone: 'America/Sao_Paulo', dateStyle: 'short', timeStyle: 'short',
}).format(new Date(value))
export const paymentDate = (value: string) => new Intl.DateTimeFormat('pt-BR', {
  timeZone: 'UTC', dateStyle: 'short',
}).format(new Date(`${value}T12:00:00Z`))
export function reasonLabel(reason: string) {
  return ({ financial_alert: 'Alerta financeiro — requer revisão', late_recording: 'Registrado após o fechamento — regularização pendente',
    before_calendar: 'Anterior ao calendário de 2027 — sem ciclo' } as Record<string, string>)[reason]
    ?? (reason ? 'Pendência financeira — consulte a gestão' : 'Sem impedimento identificado na conferência atual')
}
