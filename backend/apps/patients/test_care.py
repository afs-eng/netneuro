from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections
from django.test import TransactionTestCase, skipUnlessDBFeature
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.professionals.models import Professional

from .models import CareEvent, CareRelationship, GuardianProfile, Patient, Responsibility


def professional(username="care-professional"):
    user = get_user_model().objects.create_user(username=username, role="professional")
    return Professional.objects.create(
        user=user, display_name="Profissional fictícia", crp=f"00/{user.pk:06d}",
        specialty="Teste", approach="Teste", review_status="approved",
        crp_verified_at=timezone.now(),
    )


class CareTests(APITestCase):
    def setUp(self):
        self.patient_user = get_user_model().objects.create_user(username="care-patient")
        self.other = get_user_model().objects.create_user(username="other-patient")
        self.professional = professional()
        self.client.force_authenticate(self.patient_user)
        self.profile_url = "/api/v1/me/patient/"
        self.list_url = "/api/v1/me/care-relationships/"
        self.professional_url = "/api/v1/me/professional/care-relationships/"

    def request_link(self):
        response = self.client.post(self.profile_url, {
            "full_name": "Paciente fictício", "birth_date": "1990-01-01",
        })
        self.assertEqual(response.status_code, 201)
        response = self.client.post(self.list_url, {"professional": self.professional.pk})
        self.assertEqual(response.status_code, 201, response.data)
        return response.data["id"]

    def test_request_accept_closure_and_preserved_history(self):
        pk = self.request_link()
        self.assertEqual(CareRelationship.objects.get().status, "pending")
        self.assertEqual(self.client.get(self.list_url).data["count"], 1)
        self.client.force_authenticate(self.professional.user)
        response = self.client.post(f"{self.professional_url}{pk}/accept/", {})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], "active")
        self.client.force_authenticate(self.patient_user)
        self.assertEqual(self.client.post(
            f"{self.list_url}{pk}/request-closure/", {},
        ).status_code, 200)
        self.assertEqual(CareRelationship.objects.get().status, "active")
        self.client.force_authenticate(self.professional.user)
        response = self.client.post(f"{self.professional_url}{pk}/close/", {
            "reason": "patient_request",
        })
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], "closed")
        self.assertEqual(list(CareEvent.objects.order_by("pk").values_list("kind", flat=True)),
                         ["requested", "accepted", "closure_requested", "closed"])
        self.assertEqual(self.client.get(self.professional_url).data["count"], 1)
        self.assertEqual(self.client.post(
            f"{self.professional_url}{pk}/accept/", {},
        ).status_code, 409)
        self.assertEqual(self.client.post(f"{self.professional_url}{pk}/close/", {
            "reason": "professional_decision",
        }).status_code, 409)

    def test_isolation_no_global_patient_or_other_professional_access(self):
        pk = self.request_link()
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.list_url).data["count"], 0)
        self.assertEqual(self.client.post(
            f"{self.list_url}{pk}/request-closure/", {},
        ).status_code, 404)
        outsider = professional("outsider")
        self.client.force_authenticate(outsider.user)
        self.assertEqual(self.client.get(self.professional_url).data["count"], 0)
        for action in ("accept", "close"):
            self.assertEqual(self.client.post(f"{self.professional_url}{pk}/{action}/", {
                "reason": "professional_decision",
            }).status_code, 404)
        self.assertEqual(self.client.get("/api/v1/patients/").status_code, 404)

    def test_no_delete_edit_or_injected_fields(self):
        pk = self.request_link()
        for field in ("patient", "status", "activated_at", "is_staff"):
            self.assertEqual(self.client.post(self.list_url, {
                "professional": self.professional.pk, field: 1,
            }).status_code, 400)
        self.assertEqual(self.client.post(self.list_url, {
            "professional": self.professional.pk,
        }).status_code, 409)
        self.client.force_authenticate(self.professional.user)
        for method in ("delete", "patch", "put", "get"):
            self.assertEqual(getattr(self.client, method)(
                f"{self.professional_url}{pk}/accept/", {},
            ).status_code, 405)
        self.assertEqual(self.client.post(f"{self.professional_url}{pk}/accept/", {
            "patient": self.other.pk,
        }).status_code, 400)
        self.assertEqual(CareEvent.objects.count(), 1)

    def test_adult_profile_only_self_no_minor_promotion(self):
        self.assertEqual(self.client.get(self.profile_url).data, {"profile": None})
        for birth in ("2015-01-01", "2100-01-01"):
            self.assertEqual(self.client.post(self.profile_url, {
                "full_name": "Fictício", "birth_date": birth,
            }).status_code, 400)
        minor = Patient.objects.create(full_name="Menor fictício", birth_date="2015-01-01")
        self.assertEqual(self.client.post(self.list_url, {
            "patient": minor.pk, "professional": self.professional.pk,
        }).status_code, 400)
        self.assertEqual(self.client.post(self.list_url, {
            "professional": self.professional.pk,
        }).status_code, 400)
        self.assertFalse(CareRelationship.objects.exists())

    def test_roles_and_csrf(self):
        for user in (None, self.professional.user, get_user_model().objects.create_user(
            username="care-guardian", role="guardian", is_staff=True,
        )):
            self.client.force_authenticate(user)
            for url in (self.profile_url, self.list_url):
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {}).status_code, 403)
        self.client.force_authenticate(self.patient_user)
        pk = self.request_link()
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.professional.user)
        self.assertEqual(client.post(f"{self.professional_url}{pk}/accept/", {}).status_code, 403)
        token = client.get("/api/v1/auth/csrf/").data["csrfToken"]
        self.assertEqual(client.post(f"{self.professional_url}{pk}/accept/", {},
                                     HTTP_X_CSRFTOKEN=token).status_code, 200)
        self.client.force_authenticate(self.patient_user)
        self.assertIn("no-store", self.client.get(self.list_url)["Cache-Control"])
        self.assertEqual(self.client.get(self.professional_url).status_code, 403)

    def test_eligibility_rechecked_at_acceptance_and_unknown_reasons_rejected(self):
        pk = self.request_link()
        self.professional.review_status = "suspended"
        self.professional.save()
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.post(
            f"{self.professional_url}{pk}/accept/", {},
        ).status_code, 403)
        self.assertEqual(CareEvent.objects.count(), 1)
        self.professional.review_status = "approved"
        self.professional.save()
        self.client.post(f"{self.professional_url}{pk}/accept/", {})
        for reason in ("", "invented", "patient_request"):
            self.assertEqual(self.client.post(f"{self.professional_url}{pk}/close/", {
                "reason": reason,
            }).status_code, 400)
        self.assertEqual(self.client.post(f"{self.professional_url}{pk}/close/", {
            "reason": "professional_decision",
        }).status_code, 200)

    def test_audit_failure_rolls_back_transition(self):
        from unittest.mock import patch

        pk = self.request_link()
        self.client.force_authenticate(self.professional.user)
        with patch("apps.patients.care_views.CareEvent.objects.create", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                self.client.post(f"{self.professional_url}{pk}/accept/", {})
        self.assertEqual(CareRelationship.objects.get().status, "pending")

    def test_withdrawal_preserves_history_and_prevents_acceptance(self):
        pk = self.request_link()
        url = f"{self.list_url}{pk}/withdraw/"
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(url, {}).status_code, 404)
        self.client.force_authenticate(self.patient_user)
        self.assertEqual(self.client.post(url, {}).status_code, 200)
        self.assertEqual(self.client.post(url, {}).status_code, 409)
        self.assertEqual(CareRelationship.objects.get().status, "withdrawn")
        self.assertEqual(CareEvent.objects.filter(kind="withdrawn").count(), 1)
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.post(
            f"{self.professional_url}{pk}/accept/", {},
        ).status_code, 409)

    def test_unpublished_professional_and_minor_acceptance_blocked(self):
        self.client.post(self.profile_url, {
            "full_name": "Fictício", "birth_date": "1990-01-01",
        })
        self.professional.crp_verified_at = None
        self.professional.review_status = "pending"
        self.professional.save()
        self.assertEqual(self.client.post(self.list_url, {
            "professional": self.professional.pk,
        }).status_code, 404)
        self.professional.crp_verified_at = timezone.now()
        self.professional.review_status = "approved"
        self.professional.save()
        minor = Patient.objects.create(full_name="Menor fictício", birth_date="2015-01-01")
        link = CareRelationship.objects.create(patient=minor, professional=self.professional)
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.post(
            f"{self.professional_url}{link.pk}/accept/", {},
        ).status_code, 403)
        self.assertEqual(CareEvent.objects.count(), 0)

    def test_administration_does_not_bypass_role_or_patient_scope(self):
        pk = self.request_link()
        for superuser in (False, True):
            with self.subTest(superuser=superuser):
                administrator = get_user_model().objects.create_user(
                    username=f"synthetic-admin-{superuser}", role="patient",
                    is_staff=True, is_superuser=superuser,
                )
                self.client.force_authenticate(administrator)
                self.assertEqual(self.client.get(self.profile_url).data, {"profile": None})
                self.assertEqual(self.client.get(self.list_url).data["count"], 0)
                self.assertEqual(self.client.get(self.professional_url).status_code, 403)
                for action in ("withdraw", "request-closure"):
                    self.assertEqual(self.client.post(
                        f"{self.list_url}{pk}/{action}/", {},
                    ).status_code, 404)
                for action in ("accept", "close"):
                    self.assertEqual(self.client.post(
                        f"{self.professional_url}{pk}/{action}/", {},
                    ).status_code, 403)
        self.assertEqual(CareRelationship.objects.get().status, "pending")
        self.assertEqual(CareEvent.objects.count(), 1)

    def test_professional_with_administrative_privileges_still_needs_own_link(self):
        pk = self.request_link()
        outsider = professional("synthetic-privileged-professional")
        outsider.user.is_staff = True
        outsider.user.is_superuser = True
        outsider.user.save()
        self.client.force_authenticate(outsider.user)
        self.assertEqual(self.client.get(self.professional_url).data["count"], 0)
        for action in ("accept", "close"):
            self.assertEqual(self.client.post(
                f"{self.professional_url}{pk}/{action}/", {},
            ).status_code, 404)
        self.assertEqual(CareEvent.objects.count(), 1)
        # Privilégio administrativo não impede a atuação própria já autorizada.
        self.professional.user.is_staff = True
        self.professional.user.save()
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.post(
            f"{self.professional_url}{pk}/accept/", {},
        ).status_code, 200)

    def test_pending_guardian_with_admin_privileges_cannot_activate_minor(self):
        guardian_user = get_user_model().objects.create_user(
            username="synthetic-admin-guardian", role="guardian",
            is_staff=True, is_superuser=True,
        )
        guardian = GuardianProfile.objects.create(user=guardian_user, birth_date="1990-01-01")
        minor = Patient.objects.create(full_name="Menor sintético", birth_date="2015-01-01")
        responsibility = Responsibility.objects.create(
            guardian=guardian, patient=minor, relationship="parent",
        )
        link = CareRelationship.objects.create(patient=minor, professional=self.professional)
        self.client.force_authenticate(guardian_user)
        self.assertEqual(self.client.get(self.list_url).status_code, 403)
        self.assertEqual(self.client.post(self.list_url, {
            "patient": minor.pk, "professional": self.professional.pk,
        }).status_code, 403)
        self.assertEqual(self.client.post(
            f"{self.professional_url}{link.pk}/accept/", {},
        ).status_code, 403)
        # Nem a profissional vinculada pode contornar as pré-condições do menor.
        self.professional.user.is_staff = True
        self.professional.user.is_superuser = True
        self.professional.user.save()
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.post(
            f"{self.professional_url}{link.pk}/accept/", {},
        ).status_code, 403)
        link.refresh_from_db()
        responsibility.refresh_from_db()
        self.assertEqual(link.status, "pending")
        self.assertEqual(responsibility.status, "pending")
        self.assertFalse(CareEvent.objects.exists())

    def test_claiming_technical_responsibility_does_not_grant_permissions(self):
        pk = self.request_link()
        self.client.force_authenticate(self.professional.user)
        for field in ("is_technical_responsible", "clinical_role", "custodian", "is_superuser"):
            with self.subTest(field=field):
                self.assertEqual(self.client.post(
                    f"{self.professional_url}{pk}/accept/", {field: True},
                ).status_code, 400)
        self.assertEqual(CareRelationship.objects.get().status, "pending")
        self.assertEqual(CareEvent.objects.count(), 1)


class CareConcurrencyTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_acceptance_racing_with_withdrawal_has_one_winner(self):
        owner = get_user_model().objects.create_user(username="withdraw-race-patient")
        profile = professional("withdraw-race-professional")
        patient = Patient.objects.create(
            account=owner, full_name="Fictício", birth_date="1990-01-01",
        )
        link = CareRelationship.objects.create(patient=patient, professional=profile)
        ready = Barrier(2)

        def mutate(user, path):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(user)
                ready.wait(timeout=10)
                return client.post(path, {}).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(mutate, owner,
                            f"/api/v1/me/care-relationships/{link.pk}/withdraw/"),
                pool.submit(mutate, profile.user,
                            f"/api/v1/me/professional/care-relationships/{link.pk}/accept/"),
            ]
            self.assertEqual(sorted(f.result(timeout=15) for f in futures), [200, 409])
        link.refresh_from_db()
        self.assertIn(link.status, ("active", "withdrawn"))
        self.assertEqual(CareEvent.objects.count(), 1)

    @skipUnlessDBFeature("has_select_for_update")
    def test_only_one_concurrent_acceptance(self):
        owner = get_user_model().objects.create_user(username="race-patient")
        profile = professional("race-professional")
        patient = Patient.objects.create(
            account=owner, full_name="Fictício", birth_date="1990-01-01",
        )
        link = CareRelationship.objects.create(patient=patient, professional=profile)
        ready = Barrier(2)

        def accept():
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(profile.user)
                ready.wait(timeout=10)
                return client.post(
                    f"/api/v1/me/professional/care-relationships/{link.pk}/accept/", {},
                ).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(accept) for _ in range(2)]
            self.assertEqual(sorted(f.result(timeout=15) for f in futures), [200, 409])
        self.assertEqual(CareEvent.objects.filter(kind="accepted").count(), 1)
