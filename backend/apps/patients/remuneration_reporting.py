"""Filtros e totais de leitura; não altera lançamentos nem liberação financeira."""

from datetime import datetime

from django.db.models import Count, Exists, OuterRef, Q, Sum
from rest_framework import serializers

from .models import PaymentReceipt, RemunerationEntry
from .payout_calendar import BRASILIA
from .serializers import StrictInputSerializer


class PeriodFilters(StrictInputSerializer):
    page = serializers.IntegerField(min_value=1, default=1)
    cycle = serializers.RegexField(r'^\d{4}-\d{2}$', required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=['', 'open', 'closed', 'review'], default='')

    def validate_cycle(self, value):
        if value:
            year, month = map(int, value.split('-'))
            if not 2027 <= year <= 9999 or not 1 <= month <= 12:
                raise serializers.ValidationError(
                    'Informe o ciclo de corte em AAAA-MM, desde 2027.')
        return value


class ManagementPeriodFilters(PeriodFilters):
    search = serializers.CharField(required=False, allow_blank=True, max_length=150)
    professional = serializers.IntegerField(required=False, min_value=1)


def read_filters(query, management):
    if any(len(query.getlist(key)) != 1 for key in query):
        raise serializers.ValidationError('Informe cada filtro uma única vez.')
    payload = (ManagementPeriodFilters if management else PeriodFilters)(data=query)
    payload.is_valid(raise_exception=True)
    return payload.validated_data


def reporting_entries():
    # Exists evita multiplicar centavos quando uma consulta tem vários recibos.
    return RemunerationEntry.objects.annotate(receipt_in_review=Exists(
        PaymentReceipt.objects.filter(consultation_id=OuterRef('completion__consultation_id'),
                                      result='review')))


def review_condition():
    # Mesmos impedimentos de remuneration_closing.current_reason; testes comparam
    # resumo agregado e conferência detalhada para impedir divergência entre ambos.
    return (Q(status='review') | ~Q(completion__consultation__status='completed')
            | ~Q(completion__consultation__payment_status='paid')
            | Q(completion__consultation__needs_review=True) | Q(receipt_in_review=True)
            | Q(completion__consultation__asaassandboxpayment__financial_status__in=[
                'review', 'refunded']))


def filtered_periods(rows, filters):
    alerts = reporting_entries().filter(period_id=OuterRef('pk')).filter(review_condition())
    rows = rows.annotate(has_current_review=Exists(alerts))
    if filters.get('search'):
        text = filters['search']
        rows = rows.filter(Q(professional__display_name__icontains=text)
                           | Q(professional__crp__icontains=text))
    if filters.get('professional'):
        rows = rows.filter(professional_id=filters['professional'])
    if filters.get('cycle'):
        year, month = map(int, filters['cycle'].split('-'))
        rows = rows.filter(ends_at=datetime(year, month, 20, 17, tzinfo=BRASILIA))
    status = filters.get('status')
    if status in ('open', 'closed'):
        rows = rows.filter(closed_at__isnull=status == 'open')
    elif status == 'review':
        rows = rows.filter(has_current_review=True)
    return rows


def period_summary(periods):
    counts = periods.aggregate(
        period_count=Count('pk'), open_count=Count('pk', filter=Q(closed_at__isnull=True)),
        closed_count=Count('pk', filter=Q(closed_at__isnull=False)),
        review_period_count=Count('pk', filter=Q(has_current_review=True)),
        closed_without_snapshot_count=Count(
            'pk', filter=Q(closed_at__isnull=False, closure__isnull=True)),
    )
    historical = periods.aggregate(**{
        name: Sum(f'closure__{name}', default=0)
        for name in ('included_count', 'included_cents', 'blocked_count', 'blocked_cents')
    })
    entries = reporting_entries().filter(period_id__in=periods.values('pk'))
    review = review_condition()
    current = entries.aggregate(
        included_count=Count('pk', filter=~review),
        included_cents=Sum('amount_cents', filter=~review, default=0),
        blocked_count=Count('pk', filter=review),
        blocked_cents=Sum('amount_cents', filter=review, default=0),
    )
    outside = entries.filter(period__closure__isnull=False, closing_item__isnull=True).aggregate(
        outside_closure_count=Count('pk'), outside_closure_cents=Sum('amount_cents', default=0))
    return {**counts, 'current_totals': current, 'historical_totals': historical, **outside,
            'payment_state': 'not_released'}
