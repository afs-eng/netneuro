from calendar import monthrange
from datetime import date

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import generics, serializers
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User

from .models import GuardianProfile, Responsibility
from .serializers import (
    GuardianInputSerializer,
    GuardianSerializer,
    MinorInputSerializer,
    MinorSerializer,
)


class IsFamilyAccount(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.is_active and request.user.role in (
            User.Role.PATIENT, User.Role.GUARDIAN,
        )


@method_decorator(never_cache, name="dispatch")
class GuardianView(APIView):
    permission_classes = [IsAuthenticated, IsFamilyAccount]

    def get(self, request):
        guardian = GuardianProfile.objects.filter(user=request.user).first()
        return Response({"profile": GuardianSerializer(guardian).data if guardian else None})

    def post(self, request):
        serializer = GuardianInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                guardian = GuardianProfile.objects.create(
                    user=request.user, **serializer.validated_data,
                )
        except IntegrityError:
            return Response({"detail": "O cadastro de responsável já existe. Recarregue os dados."},
                            status=409)
        return Response(GuardianSerializer(guardian).data, status=201)


class OwnMinorQueryset:
    permission_classes = [IsAuthenticated, IsFamilyAccount]
    serializer_class = MinorSerializer

    def get_queryset(self):
        today = timezone.localdate()
        year = today.year - 18
        cutoff = date(year, today.month, min(today.day, monthrange(year, today.month)[1]))
        # O vínculo pendente permite apenas acompanhar este cadastro, nunca acesso clínico.
        # Reavaliar a maioridade a cada requisição, sem apagar o histórico.
        return Responsibility.objects.filter(
            guardian__user=self.request.user, patient__birth_date__gt=cutoff,
        ).select_related("patient").order_by("-created_at", "-pk")


@method_decorator(never_cache, name="dispatch")
class MinorListCreateView(OwnMinorQueryset, generics.ListCreateAPIView):
    def create(self, request, *args, **kwargs):
        guardian = GuardianProfile.objects.filter(user=request.user).first()
        if guardian is None:
            raise serializers.ValidationError({
                "detail": "Cadastre primeiro seus dados de responsável.",
            })
        serializer = MinorInputSerializer(data=request.data, context={"guardian": guardian})
        serializer.is_valid(raise_exception=True)
        link = serializer.save()
        return Response(MinorSerializer(link).data, status=201)


@method_decorator(never_cache, name="dispatch")
class MinorDetailView(OwnMinorQueryset, generics.RetrieveAPIView):
    pass
