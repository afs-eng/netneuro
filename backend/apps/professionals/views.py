from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import filters, viewsets
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Professional
from .serializers import OwnProfessionalSerializer, PublicProfessionalSerializer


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
