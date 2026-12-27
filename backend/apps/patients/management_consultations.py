"""Suporte somente leitura. Não usa serializers assistenciais nem chama integrações."""

from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Case, Count, Exists, F, OuterRef, Q, Value, When
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import serializers
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .asaas_payments import CHECK_FAILURES
from .models import Consultation, ConsultationEvent, PaymentReceipt
from .serializers import StrictInputSerializer

CATEGORIES = ('payment_review', 'refund_requested', 'absence', 'operational')
EVENT_KINDS = (
    'reserved', 'payment_confirmed', 'payment_review', 'rescheduled_from', 'reschedule',
    'cancel', 'late_cancellation_requested', 'completed', 'patient_absent', 'professional_absent',
    'asaas_refunded', 'asaas_review',
)
FIELDS = (
    'id', 'patient_ref', 'professional_ref', 'starts_at', 'ends_at', 'expires_at', 'status',
    'payment_status', 'needs_review', 'receipt_review', 'category', 'amount_cents', 'currency',
    'revision', 'created_at', 'asaas_financial_status',
    'asaas_last_checked_at', 'asaas_last_check_result', 'asaas_last_check_source',
    'asaas_check_attempts', 'asaas_pending_reason',
)


class ConsultationQueueAccess(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return (user.is_active and user.is_staff
                and user.has_perm('patients.view_consultation_queue'))


class QueueQuery(StrictInputSerializer):
    category = serializers.ChoiceField(choices=CATEGORIES, required=False)
    professional_id = serializers.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    consultation_id = serializers.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    page = serializers.IntegerField(min_value=1, default=1)


class DetailQuery(StrictInputSerializer):
    events_page = serializers.IntegerField(min_value=1, default=1)
    receipts_page = serializers.IntegerField(min_value=1, default=1)


def pending_rows():
    review = PaymentReceipt.objects.filter(consultation_id=OuterRef('pk'), result='review')
    uncertain = Q(asaassandboxpayment__payment_id__isnull=True,
                  asaassandboxpayment__creation_rejected=False,
                  asaassandboxpayment__isnull=False)
    check_failure = Q(asaassandboxpayment__last_check_result__in=CHECK_FAILURES)
    return Consultation.objects.annotate(receipt_review=Exists(review)).filter(
        Q(needs_review=True) | Q(receipt_review=True)
        | Q(payment_status__in=['review', 'refund_requested'])
        | Q(status__in=['patient_absent', 'professional_absent'])
        | uncertain | check_failure,
    ).annotate(
        category=Case(
            When(Q(payment_status='review') | Q(receipt_review=True)
                  | Q(asaassandboxpayment__financial_status__in=['review', 'refunded'])
                  | uncertain | check_failure,
                 then=Value('payment_review')),
            When(payment_status='refund_requested', then=Value('refund_requested')),
            When(status__in=['patient_absent', 'professional_absent'], then=Value('absence')),
            default=Value('operational'),
        ),
        patient_ref=Case(When(relationship__isnull=False, then='relationship__patient_id'),
                         default='direct_patient_id'),
        professional_ref=Case(When(relationship__isnull=False,
                                  then='relationship__professional_id'),
                               default='direct_professional_id'),
        asaas_financial_status=F('asaassandboxpayment__financial_status'),
        asaas_last_checked_at=F('asaassandboxpayment__last_checked_at'),
        asaas_last_check_result=F('asaassandboxpayment__last_check_result'),
        asaas_last_check_source=F('asaassandboxpayment__last_check_source'),
        asaas_check_attempts=F('asaassandboxpayment__check_attempts'),
        asaas_pending_reason=Case(
            When(check_failure, then=F('asaassandboxpayment__last_check_result')),
            When(uncertain, then=Value('uncertain')),
            default=Value(''),
        ),
    ).order_by('created_at', 'pk')


def summary(row, now):
    data = {key: value for key, value in row.items()
            if key not in ('patient_ref', 'professional_ref')}
    data.update(patient_id=row['patient_ref'], professional_id=row['professional_ref'])
    if row['status'] == 'reserved' and row['expires_at'] <= now:
        data['status'] = 'expired'
    if row['asaas_financial_status'] in ('review', 'refunded'):
        data['payment_status'] = 'review'
    return data


def page_data(queryset, number):
    page = Paginator(queryset, 20).get_page(number)
    return {'page': page.number, 'pages': page.paginator.num_pages,
            'count': page.paginator.count, 'results': list(page.object_list)}


@method_decorator(never_cache, name='dispatch')
class QueueBase(APIView):
    permission_classes = [IsAuthenticated, ConsultationQueueAccess]
    http_method_names = ['get', 'head', 'options']


class ConsultationQueue(QueueBase):
    def get(self, request):
        form = QueueQuery(data=request.query_params)
        form.is_valid(raise_exception=True)
        params = form.validated_data
        rows = pending_rows()
        if 'professional_id' in params:
            rows = rows.filter(professional_ref=params['professional_id'])
        if 'consultation_id' in params:
            rows = rows.filter(pk=params['consultation_id'])
        counts = rows.aggregate(**{
            category: Count('pk', filter=Q(category=category)) for category in CATEGORIES
        })
        if 'category' in params:
            rows = rows.filter(category=params['category'])
        page = page_data(rows.values(*FIELDS), params['page'])
        now = timezone.now()
        page['results'] = [summary(row, now) for row in page['results']]
        return Response({**page, 'counts': counts, 'bookings_enabled': settings.BOOKINGS_ENABLED})


class ConsultationQueueDetail(QueueBase):
    def get(self, request, pk):
        form = DetailQuery(data=request.query_params)
        form.is_valid(raise_exception=True)
        row = get_object_or_404(pending_rows().values(*FIELDS), pk=pk)
        # Só consulta metadados operacionais; não segue paciente, prontuário ou pedido PayPal.
        events = ConsultationEvent.objects.filter(
            consultation_id=pk, kind__in=EVENT_KINDS,
        ).order_by('-created_at', '-pk').values(
            'id', 'kind', 'revision', 'created_at', 'starts_at', 'ends_at', 'actor_id',
        )
        receipts = PaymentReceipt.objects.filter(consultation_id=pk).order_by(
            '-created_at', '-pk',
        ).values('id', 'provider', 'amount_cents', 'currency', 'paid_at', 'result')
        return Response({
            **summary(row, timezone.now()),
            'events': page_data(events, form.validated_data['events_page']),
            'receipts': page_data(receipts, form.validated_data['receipts_page']),
        })
