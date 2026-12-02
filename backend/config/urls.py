from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.accounts.views import CurrentUserView, HealthView
from apps.professionals.views import ProfessionalViewSet

router = DefaultRouter()
router.register("professionals", ProfessionalViewSet, basename="professional")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", HealthView.as_view(), name="health"),
    path("api/v1/me/", CurrentUserView.as_view(), name="current-user"),
    path("api/v1/", include(router.urls)),
]
