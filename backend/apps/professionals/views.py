from datetime import datetime, time, timedelta

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.patients.bookings import occupied
from apps.patients.models import Consultation

from .availability import BRASILIA, public_availability
from .availability_serializers import AvailabilityRangeSerializer, AvailabilityScheduleSerializer
from .models import AvailabilitySchedule, Professional, ProfessionalReview, SchedulingPreferences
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

    @action(detail=True, methods=["get"])
    @method_decorator(never_cache)
    def availability(self, request, pk=None):
        profile = self.get_object()
        query = AvailabilityRangeSerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        schedule = AvailabilitySchedule.objects.filter(professional=profile).first()
        preferences = SchedulingPreferences.objects.filter(professional=profile).first()
        data = public_availability(schedule, preferences, **query.validated_data)
        start = datetime.combine(query.validated_data["start"], time.min, BRASILIA)
        end = datetime.combine(query.validated_data["end"] + timedelta(days=1), time.min, BRASILIA)
        busy = list(occupied().filter(
            Consultation.for_professional(profile), starts_at__lt=end, blocked_until__gt=start,
        ).values_list(
            "starts_at", "blocked_until",
        ))
        for day in data["days"]:
            day["slots"] = [slot for slot in day["slots"] if not any(
                start < datetime.fromisoformat(slot["ends_at"]) + timedelta(
                    minutes=preferences.break_minutes,
                ) and end > datetime.fromisoformat(slot["starts_at"])
                for start, end in busy
            )]
        return Response(data)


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
            previous = profile.review_status
            for field in changed_fields:
                setattr(profile, field, data[field])
            if any(field != "whatsapp_phone" for field in changed_fields):
                profile.review_status = Professional.ReviewStatus.PENDING
            profile.revision += 1
            profile.save(update_fields=[*changed_fields, "review_status", "revision"])
            if previous != profile.review_status:
                ProfessionalReview.record(profile, request.user, previous,
                                          'Perfil público alterado pela profissional.', 'profile')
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


@method_decorator(never_cache, name="dispatch")
class OwnAvailabilityView(APIView):
    permission_classes = [IsAuthenticated, IsProfessional]

    def get(self, request):
        profile = get_object_or_404(Professional, user=request.user)
        schedule = AvailabilitySchedule.objects.filter(professional=profile).first()
        return Response(self.representation(schedule))

    @staticmethod
    def representation(schedule):
        if schedule is None:
            return {"revision": 0, "weekly": [], "exceptions": []}
        return {"revision": schedule.revision, "weekly": schedule.weekly,
                "exceptions": schedule.exceptions}

    @transaction.atomic
    def patch(self, request):
        profile = get_object_or_404(Professional.objects.select_for_update(), user=request.user)
        if profile.review_status == Professional.ReviewStatus.SUSPENDED:
            raise PermissionDenied("Perfil suspenso. Solicite revisão à administração.")
        serializer = AvailabilityScheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = dict(serializer.validated_data)
        schedule = AvailabilitySchedule.objects.filter(professional=profile).first()
        if data.pop("revision") != (schedule.revision if schedule else 0):
            return Response({
                "detail": "A agenda mudou em outra sessão. Recarregue antes de salvar."
            }, status=409)
        if schedule is None:
            schedule = AvailabilitySchedule.objects.create(professional=profile, **data)
        elif schedule.weekly != data["weekly"] or schedule.exceptions != data["exceptions"]:
            schedule.weekly = data["weekly"]
            schedule.exceptions = data["exceptions"]
            schedule.revision += 1
            schedule.save(update_fields=["weekly", "exceptions", "revision"])
        return Response(self.representation(schedule))
