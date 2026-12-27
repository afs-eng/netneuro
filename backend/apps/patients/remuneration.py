"""Lançamento inicial: sem liberação, nota, fechamento ou transferência."""

from .models import RemunerationEntry, RemunerationPeriod
from .payout_calendar import FIRST_CYCLE_START, cycle_for_completion


def record_entry(completion, consultation, professional):
    """Chamado dentro da transação com profissional/consulta bloqueadas.

    Fechamento futuro deve bloquear a mesma profissional antes de encerrar período.
    Alertas posteriores devem ser revalidados na liberação, nunca só neste snapshot.
    """
    period, reason = None, ''
    if completion.ended_at < FIRST_CYCLE_START:
        reason = 'before_calendar'
    else:
        cycle = cycle_for_completion(completion.ended_at)
        period, _ = RemunerationPeriod.objects.get_or_create(
            professional=professional, ends_at=cycle.ends_at,
            defaults={
                'starts_at': cycle.starts_at, 'start_inclusive': cycle.start_inclusive,
                'invoice_deadline_at': cycle.invoice_deadline_at,
                'expected_payment_date': cycle.expected_payment_date,
            },
        )
        if period.closed_at is not None:
            reason = 'late_recording'
        elif consultation.needs_review or consultation.payment_status != 'paid':
            reason = 'financial_alert'
        else:
            order = getattr(consultation, 'asaassandboxpayment', None)
            if order and order.financial_status in ('review', 'refunded'):
                reason = 'financial_alert'
    return RemunerationEntry.objects.create(
        completion=completion, period=period, amount_cents=consultation.professional_cents,
        currency=consultation.currency, status='review' if reason else 'pending',
        review_reason=reason,
    )
