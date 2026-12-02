from rest_framework import filters, viewsets
from rest_framework.permissions import AllowAny

from .models import Professional
from .serializers import PublicProfessionalSerializer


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
