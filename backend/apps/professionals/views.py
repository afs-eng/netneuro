from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import filters, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Professional, SchedulingPreferences
from .serializers import (
    OwnProfessionalSerializer,
    ProfessionalUpdateSerializer,
    PublicProfessionalSerializer,
    SchedulingPreferencesSerializer,
)


class ProfessionalViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    serializer_class = PublicProfessionalSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ["display_name", "specialty", "approach"]

    def get_queryset(self):
        queryset = Professional.objects.filter(
            review_status=Professional.ReviewStatus.APPROVED,
            crp_verified_at__isnull=False,
            user__is_active=True,
            user__role="professional",
        )
        specialty = self.request.query_params.get("specialty")
        return queryset.filter(specialty__iexact=specialty) if specialty else queryset


class IsProfessional(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "professional"


@method_decorator(never_cache, name="dispatch")
class OwnProfessionalView(APIView):
    permission_classes = [IsAuthenticated, IsProfessional]

    def get(self, request):
        # O identificador vem exclusivamente da sessão, nunca de parâmetros do cliente.
        profile = get_object_or_404(Professional, user=request.user)
        return Response(OwnProfessionalSerializer(profile).data)

    @transaction.atomic
    def patch(self, request):
        profile = get_object_or_404(Professional.objects.select_for_update(), user=request.user)
        if profile.review_status == Professional.ReviewStatus.SUSPENDED:
            raise PermissionDenied("Perfil suspenso. Solicite revisão à administração.")
        serializer = ProfessionalUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        if data.pop("revision") != profile.revision:
            return Response({
                "detail": "O perfil foi alterado em outra sessão ou pela administração. "
                          "Recarregue os dados antes de editar novamente."
            }, status=409)
        changed_fields = [
            field for field, value in data.items() if getattr(profile, field) != value
        ]
        if changed_fields:
            for field in changed_fields:
                setattr(profile, field, data[field])
            profile.review_status = Professional.ReviewStatus.PENDING
            profile.revision += 1
            profile.save(update_fields=[*changed_fields, "review_status", "revision"])
        return Response(OwnProfessionalSerializer(profile).data)


@method_decorator(never_cache, name="dispatch")
class OwnSchedulingPreferencesView(APIView):
    permission_classes = [IsAuthenticated, IsProfessional]

    def get(self, request):
        profile = get_object_or_404(Professional, user=request.user)
        preferences = SchedulingPreferences.objects.filter(professional=profile).first()
        if preferences is None:
            return Response({
                "session_duration_minutes": None, "break_minutes": None, "revision": 0,
            })
        return Response(SchedulingPreferencesSerializer(preferences).data)

    @transaction.atomic
    def patch(self, request):
        # Bloqueia também a primeira configuração, quando ainda não existe uma linha filha.
        profile = get_object_or_404(Professional.objects.select_for_update(), user=request.user)
        if profile.review_status == Professional.ReviewStatus.SUSPENDED:
            raise PermissionDenied("Perfil suspenso. Solicite revisão à administração.")
        serializer = SchedulingPreferencesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        preferences = SchedulingPreferences.objects.filter(professional=profile).first()
        revision = preferences.revision if preferences else 0
        if data.pop("revision") != revision:
            return Response({
                "detail": "As preferências foram alteradas em outra sessão. "
                          "Recarregue os dados antes de salvar novamente."
            }, status=409)
        if preferences is None:
            preferences = SchedulingPreferences.objects.create(professional=profile, **data)
        elif any(getattr(preferences, field) != value for field, value in data.items()):
            for field, value in data.items():
                setattr(preferences, field, value)
            preferences.revision += 1
            preferences.save(update_fields=[*data, "revision"])
        return Response(SchedulingPreferencesSerializer(preferences).data)
