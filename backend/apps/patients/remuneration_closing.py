"""Conferência e snapshot financeiro. Não aprova notas nem solicita transferências."""

import json

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from apps.professionals.models import Professional

from .care_views import Conflict
from .models import (
    Consultation,
    RemunerationClosingItem,
    RemunerationClosure,
    RemunerationEntry,
    RemunerationPeriod,
)


def can_view(user):
    return (user.is_authenticated and user.is_active and user.is_staff
            and user.has_perm('patients.view_remuneration_finance'))


def can_close(user):
    return can_view(user) and user.has_perm('patients.close_remuneration_period')


def entries_for(period=None, professional=None):
    rows = RemunerationEntry.objects.select_related(
        'completion__consultation__asaassandboxpayment', 'closing_item',
    ).prefetch_related('completion__consultation__receipts').order_by('pk')
    if period is not None:
        return rows.filter(period=period)
    return rows.filter(period__isnull=True).filter(
        Q(completion__consultation__direct_professional=professional)
        | Q(completion__consultation__relationship__professional=professional))


def current_reason(entry):
    consultation = entry.completion.consultation
    order = getattr(consultation, 'asaassandboxpayment', None)
    if (consultation.status != 'completed' or consultation.payment_status != 'paid'
            or consultation.needs_review
            or any(receipt.result == 'review' for receipt in consultation.receipts.all())
            or (order and order.financial_status in ('review', 'refunded'))):
        return 'financial_alert'
    return entry.review_reason if entry.status == 'review' else ''


def confirmation_for(entries):
    # Comparação integral com a prévia, nunca valores aceitos do cliente.
    return json.dumps([
        [entry.pk, entry.amount_cents, entry.currency, entry.status, entry.review_reason,
         entry.completion.consultation.revision, current_reason(entry)] for entry in entries
    ], separators=(',', ':'))


@transaction.atomic
def close_period(period_id, actor, confirmation):
    if not can_close(actor):
        raise PermissionDenied('Permissão financeira de fechamento necessária.')
    reference = get_object_or_404(RemunerationPeriod, pk=period_id)
    # Ordem compartilhada com conclusão/pagamento: profissional antes de consulta.
    # Não adquire paciente/vínculo depois, evitando inversão com esses escritores.
    Professional.objects.select_for_update().get(pk=reference.professional_id)
    period = RemunerationPeriod.objects.select_for_update().get(pk=period_id)
    existing = RemunerationClosure.objects.filter(period=period).first()
    if existing:
        return existing  # Retry após resposta perdida não cria novo snapshot.
    if period.closed_at:
        raise Conflict('Período encerrado anteriormente, sem snapshot. Revisão necessária.')
    now = timezone.now()
    if now <= period.ends_at:
        raise Conflict('O ciclo só pode ser encerrado após o corte das 17h de Brasília.')
    consultation_ids = RemunerationEntry.objects.filter(period=period).values_list(
        'completion__consultation_id', flat=True)
    list(Consultation.objects.select_for_update().filter(pk__in=consultation_ids)
         .order_by('pk').values_list('pk', flat=True))
    entries = list(entries_for(period))
    if confirmation != confirmation_for(entries):
        raise Conflict('Os lançamentos mudaram. Atualize e confira o demonstrativo novamente.')
    included = [entry for entry in entries if not current_reason(entry)]
    blocked = [entry for entry in entries if current_reason(entry)]
    closure = RemunerationClosure.objects.create(
        period=period, actor=actor,
        included_count=len(included), included_cents=sum(e.amount_cents for e in included),
        blocked_count=len(blocked), blocked_cents=sum(e.amount_cents for e in blocked),
    )
    RemunerationClosingItem.objects.bulk_create([
        RemunerationClosingItem(closure=closure, entry=entry, amount_cents=entry.amount_cents,
                                reason=current_reason(entry)) for entry in entries
    ])
    period.closed_at = now
    period.save(update_fields=['closed_at'])
    return closure
