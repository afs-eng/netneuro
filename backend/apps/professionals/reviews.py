from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.patients.models import Consultation
from apps.patients.serializers import StrictInputSerializer
from config.parsers import BoundedJSONParser

from .models import Professional, ProfessionalReview


class ReviewAccess(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return (user.is_active and user.is_staff
                and user.has_perm('professionals.view_review_queue')
                and (request.method != 'POST' or user.has_perm('professionals.decide_review')))


class ReviewQuery(StrictInputSerializer):
    status = serializers.ChoiceField(choices=Professional.ReviewStatus.choices, required=False)
    search = serializers.CharField(max_length=150, allow_blank=True, default='')
    page = serializers.IntegerField(min_value=1, default=1)


class Decision(StrictInputSerializer):
    revision = serializers.IntegerField(min_value=1)
    status = serializers.ChoiceField(choices=Professional.ReviewStatus.choices)
    reason = serializers.CharField(max_length=500)
    checked_crp = serializers.CharField(max_length=20, required=False)


def summary(profile):
    return {
        'id': profile.pk, 'display_name': profile.display_name, 'crp': profile.crp,
        'status': profile.review_status, 'created_at': profile.created_at,
        'eligible_account': profile.user.is_active and profile.user.role == 'professional',
    }


def detail(profile, user, page=1):
    visits = Consultation.objects.filter(
        Consultation.for_professional(profile), status='confirmed', ends_at__gt=timezone.now(),
    )
    history = Paginator(profile.reviews.all(), 10).get_page(page)
    return {
        **summary(profile), 'account_name': profile.user.get_full_name(),
        'specialty': profile.specialty, 'approach': profile.approach, 'bio': profile.bio,
        'revision': profile.revision, 'crp_verified_at': profile.crp_verified_at,
        'confirmed_visits': visits.count(), 'own_profile': profile.user_id == user.pk,
        'can_decide': profile.user_id != user.pk and user.has_perm('professionals.decide_review'),
        'page': history.number, 'pages': history.paginator.num_pages,
        'history': [{
            'revision': item.revision, 'previous': item.previous, 'status': item.status,
            'actor_id': item.actor_id, 'source': item.source, 'created_at': item.created_at,
            'reason': item.reason, 'crp': item.crp, 'verified_at': item.verified_at,
        } for item in history],
    }


@method_decorator(never_cache, name='dispatch')
class ReviewBase(APIView):
    permission_classes = [IsAuthenticated, ReviewAccess]
    parser_classes = [BoundedJSONParser]


class ReviewQueue(ReviewBase):
    def get(self, request):
        form = ReviewQuery(data=request.query_params)
        form.is_valid(raise_exception=True)
        params = form.validated_data
        profiles = Professional.objects.select_related('user').order_by('created_at', 'pk')
        counts = profiles.aggregate(**{
            state: Count('pk', filter=Q(review_status=state))
            for state in Professional.ReviewStatus.values
        })
        if 'status' in params:
            profiles = profiles.filter(review_status=params['status'])
        if term := params['search']:
            profiles = profiles.filter(Q(display_name__icontains=term) | Q(crp__icontains=term))
        page = Paginator(profiles, 15).get_page(params['page'])
        return Response({
            'counts': counts, 'page': page.number, 'pages': page.paginator.num_pages,
            'count': page.paginator.count, 'results': [summary(profile) for profile in page],
        })


class ReviewDetail(ReviewBase):
    def get(self, request, pk):
        profile = get_object_or_404(Professional.objects.select_related('user'), pk=pk)
        return Response(detail(profile, request.user, request.query_params.get('page', 1)))

    @transaction.atomic
    def post(self, request, pk):
        form = Decision(data=request.data)
        form.is_valid(raise_exception=True)
        data = form.validated_data
        profile = get_object_or_404(
            Professional.objects.select_related('user').select_for_update(), pk=pk,
        )
        if profile.user_id == request.user.pk:
            raise PermissionDenied('Outra pessoa deve revisar seu cadastro.')
        if profile.revision != data['revision']:
            return Response({'detail': 'O perfil mudou. Recarregue e revise a versão atual.'},
                            status=409)
        previous = profile.review_status
        if previous == data['status']:
            raise serializers.ValidationError('Escolha uma situação diferente da atual.')
        if data['status'] == 'approved':
            if not profile.user.is_active or profile.user.role != 'professional':
                raise serializers.ValidationError('A aprovação exige uma conta profissional ativa.')
            if not profile.crp or data.get('checked_crp') != profile.crp:
                raise serializers.ValidationError('Confira a inscrição e digite o CRP completo.')
            profile.crp_verified_at = timezone.now()
        profile.review_status = data['status']
        profile.revision += 1
        profile.save(update_fields=['review_status', 'revision', 'crp_verified_at'])
        ProfessionalReview.record(profile, request.user, previous, data['reason'], 'management')
        return Response(detail(profile, request.user))
