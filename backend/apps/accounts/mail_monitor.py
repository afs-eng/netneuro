from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Case, Count, Q, Value, When
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import serializers
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.patients.serializers import StrictInputSerializer

from .models import MailJob

STATES = ('queued', 'working', 'accepted', 'rejected', 'exhausted', 'discarded', 'stopped')


class MailMonitorAccess(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return (user.is_active and user.is_staff and user.has_perm('accounts.view_mail_monitor'))


class MonitorQuery(StrictInputSerializer):
    status = serializers.ChoiceField(choices=STATES, required=False)
    account_id = serializers.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    page = serializers.IntegerField(min_value=1, default=1)


@method_decorator(never_cache, name='dispatch')
class MailMonitor(APIView):
    permission_classes = [IsAuthenticated, MailMonitorAccess]

    def get(self, request):
        form = MonitorQuery(data=request.query_params)
        form.is_valid(raise_exception=True)
        params = form.validated_data
        jobs = MailJob.objects.annotate(monitor_status=Case(
            When(sent__isnull=False, then=Value('accepted')),
            When(due__isnull=False, attempts__gt=0, then=Value('working')),
            When(due__isnull=False, then=Value('queued')),
            When(processing_result='rejected', then=Value('rejected')),
            When(processing_result='exhausted', then=Value('exhausted')),
            When(processing_result__in=['obsolete', 'superseded'], then=Value('discarded')),
            default=Value('stopped'),
        )).order_by('-created', '-pk')
        if 'account_id' in params:
            jobs = jobs.filter(user_id=params['account_id'])
        counts = jobs.aggregate(**{
            state: Count('pk', filter=Q(monitor_status=state)) for state in STATES
        })
        if 'status' in params:
            jobs = jobs.filter(monitor_status=params['status'])
        page = Paginator(jobs, 20).get_page(params['page'])
        # Projeção explícita: não carregar e-mail, fingerprint, código ou dados da consulta.
        rows = page.object_list.values('id', 'user_id', 'kind', 'monitor_status',
                                       'created', 'due', 'sent', 'attempts')
        return Response({
            'mail_enabled': settings.MAIL_ENABLED,
            'counts': counts, 'page': page.number, 'pages': page.paginator.num_pages,
            'count': page.paginator.count,
            'results': [{
                'id': row['id'], 'account_id': row['user_id'], 'kind': row['kind'],
                'status': row['monitor_status'], 'created': row['created'],
                'due': row['due'], 'accepted_at': row['sent'], 'attempts': row['attempts'],
            } for row in rows],
        })
