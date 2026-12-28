from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.accounts.mail_monitor import MailMonitor
from apps.accounts.profile import OwnProfileView
from apps.accounts.views import (
    CsrfView,
    CurrentUserView,
    EmailCodeView,
    HealthView,
    LoginView,
    LogoutView,
    PasswordResetView,
    ReadinessView,
    RegisterView,
)
from apps.patients.asaas_customer_views import OwnAsaasCustomerView
from apps.patients.asaas_views import AsaasSandboxWebhookView
from apps.patients.booking_views import (
    ConsultationActionView,
    ConsultationDetailView,
    ConsultationListView,
)
from apps.patients.care_views import (
    AdultProfileView,
    PatientClosureRequestView,
    PatientRelationshipView,
    ProfessionalRelationshipActionView,
    ProfessionalRelationshipView,
)
from apps.patients.management_consultations import ConsultationQueue, ConsultationQueueDetail
from apps.patients.paypal_views import PayPalSandboxWebhookView
from apps.patients.record_views import (
    DraftDetailView,
    DraftListCreateView,
    RecordAddendaView,
    RecordFinalizeView,
)
from apps.patients.remuneration_views import (
    ManagementRemunerationDetail,
    ManagementRemunerationList,
    RemunerationDetail,
    RemunerationList,
)
from apps.patients.views import GuardianView, MinorDetailView, MinorListCreateView
from apps.professionals.reviews import ReviewDetail, ReviewQueue
from apps.professionals.views import (
    OwnAvailabilityView,
    OwnProfessionalView,
    OwnSchedulingPreferencesView,
    ProfessionalViewSet,
)

router = DefaultRouter()
router.register("professionals", ProfessionalViewSet, basename="professional")

urlpatterns = [
    path('api/v1/management/remuneration/', ManagementRemunerationList.as_view()),
    path('api/v1/management/remuneration/<int:pk>/', ManagementRemunerationDetail.as_view()),
    path('api/v1/me/professional/remuneration/', RemunerationList.as_view()),
    path('api/v1/me/professional/remuneration/unallocated/', RemunerationDetail.as_view()),
    path('api/v1/me/professional/remuneration/<int:pk>/', RemunerationDetail.as_view()),
    path('api/v1/me/payments/asaas/sandbox/customer/', OwnAsaasCustomerView.as_view(),
         name='own-asaas-customer'),
    path("api/v1/payments/asaas/sandbox/webhook/", AsaasSandboxWebhookView.as_view(),
         name="asaas-sandbox-webhook"),
    path("admin/", admin.site.urls),
    path('api/v1/management/consultations/', ConsultationQueue.as_view(),
         name='consultation-queue'),
    path('api/v1/management/consultations/<int:pk>/', ConsultationQueueDetail.as_view(),
         name='consultation-queue-detail'),
    path('api/v1/management/mail/', MailMonitor.as_view(), name='mail-monitor'),
    path('api/v1/management/reviews/', ReviewQueue.as_view(), name='review-queue'),
    path('api/v1/management/reviews/<int:pk>/', ReviewDetail.as_view(), name='review-detail'),
    path("api/v1/health/", HealthView.as_view(), name="health"),
    path("api/v1/ready/", ReadinessView.as_view(), name="readiness"),
    path("api/v1/payments/paypal/sandbox/webhook/", PayPalSandboxWebhookView.as_view(),
         name="paypal-sandbox-webhook"),
    path("api/v1/me/", CurrentUserView.as_view(), name="current-user"),
    path('api/v1/auth/reset/', PasswordResetView.as_view(), name='auth-reset'),
    path('api/v1/auth/verify-email/', EmailCodeView.as_view(), name='verify-email'),
    path("api/v1/me/profile/", OwnProfileView.as_view(), name="own-profile"),
    path("api/v1/me/consultations/", ConsultationListView.as_view(), name="consultation-list"),
    path("api/v1/me/consultations/<int:pk>/", ConsultationDetailView.as_view(),
         name="consultation-detail"),
    path("api/v1/me/consultations/<int:pk>/cancel/", ConsultationActionView.as_view(),
         name="consultation-cancel"),
    path("api/v1/me/consultations/<int:pk>/reschedule/",
         ConsultationActionView.as_view(action="reschedule"), name="consultation-reschedule"),
    path("api/v1/me/consultations/<int:pk>/outcome/",
         ConsultationActionView.as_view(action="outcome"), name="consultation-outcome"),
    path("api/v1/me/consultations/<int:pk>/checkout/",
         ConsultationActionView.as_view(action="checkout"), name="consultation-checkout"),
    path("api/v1/me/consultations/<int:pk>/verify-payment/",
         ConsultationActionView.as_view(action="verify-payment"),
          name="consultation-verify-payment"),
    path("api/v1/me/consultations/<int:pk>/asaas-checkout/",
         ConsultationActionView.as_view(action="asaas-checkout"),
         name="consultation-asaas-checkout"),
    path("api/v1/me/consultations/<int:pk>/asaas-verify-payment/",
         ConsultationActionView.as_view(action="asaas-verify-payment"),
         name="consultation-asaas-verify-payment"),
    path("api/v1/me/consultations/<int:pk>/room/",
         ConsultationActionView.as_view(action="room"), name="consultation-room"),
    path("api/v1/me/consultations/<int:pk>/contact/",
         ConsultationActionView.as_view(action="contact"), name="consultation-contact"),
    path("api/v1/me/consultations/<int:pk>/contact-consent/",
         ConsultationActionView.as_view(action="contact-consent"),
         name="consultation-contact-consent"),
    path("api/v1/me/patient/", AdultProfileView.as_view(), name="patient-self"),
    path("api/v1/me/care-relationships/", PatientRelationshipView.as_view(), name="patient-care"),
    path("api/v1/me/care-relationships/<int:pk>/request-closure/",
         PatientClosureRequestView.as_view(), name="patient-care-closure"),
    path("api/v1/me/care-relationships/<int:pk>/withdraw/",
         PatientClosureRequestView.as_view(action="withdraw"), name="patient-care-withdraw"),
    path("api/v1/me/professional/care-relationships/",
         ProfessionalRelationshipView.as_view(), name="professional-care"),
    path("api/v1/me/professional/care-relationships/<int:pk>/records/",
         DraftListCreateView.as_view(), name="clinical-draft-list"),
    path("api/v1/me/professional/care-relationships/<int:pk>/records/<int:record_pk>/",
         DraftDetailView.as_view(), name="clinical-draft-detail"),
    path("api/v1/me/professional/care-relationships/<int:pk>/records/<int:record_pk>/finalize/",
         RecordFinalizeView.as_view(), name="clinical-record-finalize"),
    path("api/v1/me/professional/care-relationships/<int:pk>/records/<int:record_pk>/addenda/",
         RecordAddendaView.as_view(), name="clinical-record-addenda"),
    path("api/v1/me/professional/care-relationships/<int:pk>/accept/",
         ProfessionalRelationshipActionView.as_view(), name="professional-care-accept"),
    path("api/v1/me/professional/care-relationships/<int:pk>/close/",
         ProfessionalRelationshipActionView.as_view(action="close"),
         name="professional-care-close"),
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
