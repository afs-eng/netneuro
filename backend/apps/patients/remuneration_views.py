"""Extrato mínimo, por titular ou permissão financeira; sem acesso clínico."""

from django.core.paginator import Paginator
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import serializers
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.professionals.models import Professional
from config.parsers import BoundedJSONParser

from . import remuneration_closing as closing
from .care_views import IsProfessional
from .models import RemunerationPeriod
from .remuneration_reporting import filtered_periods, period_summary, read_filters
from .serializers import StrictInputSerializer


class FinanceAccess(BasePermission):
    def has_permission(self, request, view):
        return (closing.can_view(request.user) if request.method in ('GET', 'HEAD', 'OPTIONS')
                else closing.can_close(request.user))


class ClosingInput(StrictInputSerializer):
    confirmation = serializers.CharField(max_length=250000, trim_whitespace=False)


def paginate(rows, request):
    field = serializers.IntegerField(min_value=1)
    number = field.run_validation(request.query_params.get('page', '1'))
    page = Paginator(rows, 25).get_page(number)
    return page, {'page': page.number, 'pages': page.paginator.num_pages,
                  'count': page.paginator.count}


def period_output(period, management=False):
    closure = getattr(period, 'closure', None)
    snapshot = None if closure is None else {
        'id': closure.pk, 'created_at': closure.created_at,
        'included_count': closure.included_count, 'included_cents': closure.included_cents,
        'blocked_count': closure.blocked_count, 'blocked_cents': closure.blocked_cents,
    }
    if snapshot is not None and management:
        snapshot['actor_id'] = closure.actor_id
    result = {
        'id': period.pk, 'professional_id': period.professional_id,
        'professional_name': period.professional.display_name,
        'starts_at': period.starts_at, 'start_inclusive': period.start_inclusive,
        'ends_at': period.ends_at, 'closed_at': period.closed_at,
        'invoice_deadline_at': period.invoice_deadline_at,
        'expected_payment_date': period.expected_payment_date, 'closure': snapshot,
    }
    if hasattr(period, 'has_current_review'):
        result['has_current_review'] = period.has_current_review
    return result


def totals(entries):
    clear = [entry for entry in entries if not closing.current_reason(entry)]
    blocked = [entry for entry in entries if closing.current_reason(entry)]
    return {'included_count': len(clear), 'included_cents': sum(e.amount_cents for e in clear),
            'blocked_count': len(blocked), 'blocked_cents': sum(e.amount_cents for e in blocked)}


def entry_output(entry):
    item = getattr(entry, 'closing_item', None)
    return {
        'id': entry.pk, 'consultation_id': entry.completion.consultation_id,
        'ended_at': entry.completion.ended_at, 'recorded_at': entry.completion.recorded_at,
        'amount_cents': entry.amount_cents, 'currency': entry.currency,
        'current_reason': closing.current_reason(entry),
        'closing_state': ('blocked' if item.reason else 'included') if item else 'outside',
        'closing_reason': item.reason if item else None,
        'closing_amount_cents': item.amount_cents if item else None,
    }


@method_decorator(never_cache, name='dispatch')
class RemunerationList(APIView):
    permission_classes = [IsAuthenticated, IsProfessional]
    management = False

    def professional(self, request):
        return get_object_or_404(Professional, user=request.user)

    def periods(self, request):
        rows = RemunerationPeriod.objects.select_related('professional', 'closure')
        if not self.management:
            rows = rows.filter(professional=self.professional(request))
        return rows.order_by('-ends_at', 'pk')

    def get(self, request):
        filters = read_filters(request.query_params, self.management)
        periods = filtered_periods(self.periods(request), filters)
        page, data = paginate(periods, request)
        data['summary'] = period_summary(periods)
        data['results'] = [period_output(row, self.management) for row in page]
        data['unallocated_count'], data['unallocated_cents'] = 0, 0
        if not self.management:
            unallocated = closing.entries_for(professional=self.professional(request)).aggregate(
                count=Count('pk'), cents=Sum('amount_cents'))
            data['unallocated_count'] = unallocated['count']
            data['unallocated_cents'] = unallocated['cents'] or 0
        return Response(data)


class ManagementRemunerationList(RemunerationList):
    permission_classes = [IsAuthenticated, FinanceAccess]
    management = True


class RemunerationDetail(RemunerationList):
    parser_classes = [BoundedJSONParser]

    def get(self, request, pk=None):
        period = get_object_or_404(self.periods(request), pk=pk) if pk else None
        entries = list(closing.entries_for(period, None if period else self.professional(request)))
        page, data = paginate(entries, request)
        data.update({
            'period': period_output(period, self.management) if period else None,
            'closure': period_output(period, self.management)['closure'] if period else None,
            'current_totals': totals(entries), 'payment_state': 'not_released',
            'outside_closure_count': sum(not hasattr(e, 'closing_item') for e in entries)
            if period and getattr(period, 'closure', None) else 0,
            'results': [entry_output(entry) for entry in page],
            'can_close': bool(self.management and period and not period.closed_at
                              and timezone.now() > period.ends_at
                              and closing.can_close(request.user)),
        })
        if self.management and period and not period.closed_at:
            data['confirmation'] = closing.confirmation_for(entries)
        return Response(data)


class ManagementRemunerationDetail(RemunerationDetail):
    permission_classes = [IsAuthenticated, FinanceAccess]
    management = True

    def post(self, request, pk):
        payload = ClosingInput(data=request.data)
        payload.is_valid(raise_exception=True)
        closing.close_period(pk, request.user, payload.validated_data['confirmation'])
        return self.get(request, pk)
