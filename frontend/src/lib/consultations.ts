export type BookingSelection = { professionalId: number; professionalName: string; startsAt: string }
export type Consultation = {
  id: number; professional_id: number; professional_name: string; patient_name: string
  starts_at: string; ends_at: string; expires_at: string; revision: number
  amount_cents: number; professional_cents: number; currency: string; needs_review: boolean
  paypal_checkout_started?: boolean
  asaas_checkout_started?: boolean
  asaas_financial_status?: 'pending' | 'received' | 'review' | 'refunded' | null
  checkout_provider?: 'paypal-sandbox' | 'asaas-sandbox' | null
  patient_contact_allowed: boolean; contact_opens_at: string
  completion?: { ended_at: string; recorded_at: string } | null
  status: 'reserved' | 'expired' | 'confirmed' | 'cancelled' | 'completed' | 'patient_absent' | 'professional_absent'
  payment_status: 'not_configured' | 'paid' | 'review' | 'refund_requested'
  events: { kind: string; starts_at: string; ends_at: string; revision: number; created_at: string }[]
}
export type ConsultationPage = {
  count: number; next: string | null; results: Consultation[]; asaas_pix_available?: boolean
}
export const consultationStatuses: Record<Consultation['status'], string> = {
  reserved: 'Reserva temporária — não confirmada', expired: 'Reserva expirada',
  confirmed: 'Consulta confirmada', cancelled: 'Cancelada', completed: 'Atendimento realizado',
  patient_absent: 'Ausência do paciente', professional_absent: 'Ausência da profissional',
}
export const paymentStatuses: Record<Consultation['payment_status'], string> = {
  not_configured: 'Aguardando pagamento de teste', paid: 'Pagamento recebido',
  review: 'Pagamento em conciliação', refund_requested: 'Reembolso solicitado — ainda não devolvido',
}
export const consultationEvents: Record<string, string> = {
  asaas_review: 'Pendência financeira Asaas — requer análise',
  asaas_refunded: 'Estorno confirmado no Asaas — requer análise',
  contact_allowed: 'Paciente autorizou contato pelo WhatsApp',
  contact_revoked: 'Paciente retirou a autorização de contato',
  reserved: 'Reserva criada', cancel: 'Cancelamento registrado',
  late_cancellation_requested: 'Cancelamento tardio encaminhado para análise',
  rescheduled_from: 'Horário anterior preservado', reschedule: 'Novo horário garantido',
  payment_confirmed: 'Recebimento verificado', payment_review: 'Pagamento encaminhado à conciliação',
  completed: 'Atendimento realizado', patient_absent: 'Ausência do paciente',
  professional_absent: 'Ausência da profissional',
}
export function consultationDate(value: string) {
  return new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Sao_Paulo',
  }).format(new Date(value))
}
