from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.accounts.views import (
    CsrfView,
    CurrentUserView,
    HealthView,
    LoginView,
    LogoutView,
    RegisterView,
)
from apps.patients.views import GuardianView, MinorDetailView, MinorListCreateView
from apps.professionals.views import (
    OwnAvailabilityView,
    OwnProfessionalView,
    OwnSchedulingPreferencesView,
    ProfessionalViewSet,
)

router = DefaultRouter()
router.register("professionals", ProfessionalViewSet, basename="professional")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", HealthView.as_view(), name="health"),
    path("api/v1/me/", CurrentUserView.as_view(), name="current-user"),
    path("api/v1/me/guardian/", GuardianView.as_view(), name="guardian-self"),
    path("api/v1/me/minors/", MinorListCreateView.as_view(), name="minor-list"),
    path("api/v1/me/minors/<int:pk>/", MinorDetailView.as_view(), name="minor-detail"),
    path("api/v1/me/professional/", OwnProfessionalView.as_view(), name="professional-self"),
    path("api/v1/me/professional/scheduling/", OwnSchedulingPreferencesView.as_view(),
         name="professional-scheduling"),
    path("api/v1/me/professional/availability/", OwnAvailabilityView.as_view(),
         name="professional-availability-self"),
    path("api/v1/auth/csrf/", CsrfView.as_view(), name="auth-csrf"),
    path("api/v1/auth/register/", RegisterView.as_view(), name="auth-register"),
    path("api/v1/auth/login/", LoginView.as_view(), name="auth-login"),
    path("api/v1/auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("api/v1/", include(router.urls)),
]
