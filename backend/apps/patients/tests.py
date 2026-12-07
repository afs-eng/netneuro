from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from .models import GuardianProfile, Patient, Responsibility


@override_settings(ALLOWED_HOSTS=["testserver"])
class FamilyAPITests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="responsavel", role="guardian")
        self.other = get_user_model().objects.create_user(username="outra-familia")
        self.client.force_authenticate(self.user)
        self.guardian_url = "/api/v1/me/guardian/"
        self.minors_url = "/api/v1/me/minors/"
        self.guardian_data = {"birth_date": "1990-06-15"}
        self.minor_data = {
            "full_name": "Menor Fictício", "birth_date": "2015-02-10", "relationship": "parent",
        }

    def create_family(self):
        self.assertEqual(self.client.post(self.guardian_url, self.guardian_data).status_code, 201)
        response = self.client.post(self.minors_url, self.minor_data)
        self.assertEqual(response.status_code, 201)
        return response.data

    def test_create_separate_patient_and_pending_relationship_without_login(self):
        data = self.create_family()
        self.assertEqual(data["status"], "pending")
        self.assertEqual(data["full_name"], "Menor Fictício")
        self.assertEqual(Patient.objects.count(), 1)
        self.assertEqual(get_user_model().objects.count(), 2)
        self.assertEqual(Responsibility.objects.get().guardian.user_id, self.user.pk)
        self.assertNotIn("user", data)
        self.assertNotIn("guardian", data)
        response = self.client.get(self.minors_url)
        self.assertEqual(response.data["count"], 1)
        self.assertIn("no-store", response["Cache-Control"])

    def test_other_family_cannot_list_or_retrieve_and_no_public_detail(self):
        data = self.create_family()
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.minors_url).data["count"], 0)
        url = f"{self.minors_url}{data['id']}/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get(url).status_code, 200)
        for method in (self.client.patch, self.client.put, self.client.delete):
            self.assertEqual(method(url, {}).status_code, 405)

    def test_requires_guardian_profile(self):
        response = self.client.get(self.guardian_url)
        self.assertEqual(response.json(), {"profile": None})
        self.assertEqual(self.client.post(self.minors_url, self.minor_data).status_code, 400)
        self.assertFalse(Patient.objects.exists())

    def test_guardian_is_immutable_and_rejects_undeclared_fields(self):
        for field in ("user", "verified_at", "status", "id"):
            response = self.client.post(self.guardian_url, {**self.guardian_data, field: 1})
            self.assertEqual(response.status_code, 400)
        self.client.post(self.guardian_url, self.guardian_data)
        self.assertEqual(self.client.post(self.guardian_url, self.guardian_data).status_code, 409)
        self.assertEqual(self.client.patch(self.guardian_url, {}).status_code, 405)

    def test_rejects_minor_or_future_guardian_and_adult_or_future_patient(self):
        with patch("apps.patients.serializers.timezone.localdate", return_value=date(2026, 12, 7)):
            for birth in ("2008-12-08", "2027-01-01", "invalid"):
                self.assertEqual(self.client.post(
                    self.guardian_url, {"birth_date": birth},
                ).status_code, 400)
            self.assertEqual(self.client.post(
                self.guardian_url, {"birth_date": "2008-12-07"},
            ).status_code, 201)
            for birth in ("2008-12-07", "2027-01-01", "invalid"):
                self.assertEqual(self.client.post(
                    self.minors_url, {**self.minor_data, "birth_date": birth},
                ).status_code, 400)
            self.assertEqual(self.client.post(
                self.minors_url, {**self.minor_data, "birth_date": "2008-12-08"},
            ).status_code, 201)

    def test_unauthenticated_inactive_and_professional_including_staff_denied(self):
        for user in (None, get_user_model().objects.create_user(
            username="profissional", role="professional", is_staff=True,
        ), get_user_model().objects.create_user(username="inactive", is_active=False)):
            self.client.force_authenticate(user)
            for url in (self.guardian_url, self.minors_url):
                self.assertEqual(self.client.get(url).status_code, 403)
                self.assertEqual(self.client.post(url, {}).status_code, 403)

    def test_patient_account_can_be_guardian_without_patient_record_for_adult(self):
        self.client.force_authenticate(self.other)
        self.create_family()
        self.assertEqual(Patient.objects.count(), 1)
        self.other.refresh_from_db()
        self.assertEqual(self.other.role, "patient")

    def test_no_assignment_of_an_existing_patient_or_administrative_fields(self):
        self.client.post(self.guardian_url, self.guardian_data)
        for field in ("patient", "guardian", "status", "verified_at", "id", "user", "created_at"):
            response = self.client.post(self.minors_url, {**self.minor_data, field: 1})
            self.assertEqual(response.status_code, 400, field)
        for data in ({}, {**self.minor_data, "full_name": "   "},
                     {**self.minor_data, "relationship": "verified"}):
            self.assertEqual(self.client.post(self.minors_url, data).status_code, 400)
        self.assertFalse(Patient.objects.exists())

    def test_creation_is_atomic(self):
        self.client.post(self.guardian_url, self.guardian_data)
        with patch("apps.patients.serializers.Responsibility.objects.create",
                   side_effect=RuntimeError("synthetic failure")):
            with self.assertRaises(RuntimeError):
                self.client.post(self.minors_url, self.minor_data)
        self.assertFalse(Patient.objects.exists())

    def test_majority_ends_metadata_access_without_deleting_history(self):
        data = self.create_family()
        Patient.objects.filter(pk=Responsibility.objects.get().patient_id).update(
            birth_date=date(2008, 12, 7),
        )
        with patch("apps.patients.views.timezone.localdate", return_value=date(2026, 12, 7)):
            self.assertEqual(self.client.get(self.minors_url).data["count"], 0)
            self.assertEqual(self.client.get(f"{self.minors_url}{data['id']}/").status_code, 404)
        self.assertEqual(Patient.objects.count(), 1)
        self.assertEqual(Responsibility.objects.count(), 1)

    def test_unique_relationship(self):
        self.create_family()
        link = Responsibility.objects.get()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Responsibility.objects.create(
                guardian=link.guardian, patient=link.patient, relationship="parent",
            )

    def test_session_requires_csrf(self):
        self.create_family()
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.user)
        for url, data in ((self.guardian_url, self.guardian_data),
                          (self.minors_url, self.minor_data)):
            self.assertEqual(client.post(url, data).status_code, 403)

    def test_multiple_minors_and_pagination_are_scoped_to_account(self):
        self.create_family()
        guardian = GuardianProfile.objects.get(user=self.user)
        for index in range(21):
            patient = Patient.objects.create(
                full_name=f"Menor sintético {index}", birth_date=date(2015, 1, 1),
            )
            Responsibility.objects.create(
                guardian=guardian, patient=patient, relationship="legal_guardian",
            )
        first_page = self.client.get(self.minors_url)
        self.assertEqual(first_page.data["count"], 22)
        self.assertEqual(len(first_page.data["results"]), 20)
        self.assertIsNotNone(first_page.data["next"])
        second_page = self.client.get(self.minors_url, {"page": 2})
        self.assertEqual(len(second_page.data["results"]), 2)
        self.assertIsNone(second_page.data["next"])
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get(self.minors_url).data["count"], 0)

    def test_leap_birthdate_turns_adult_on_march_first(self):
        self.create_family()
        patient = Responsibility.objects.get().patient
        patient.birth_date = date(2008, 2, 29)
        patient.save()
        for today, expected in ((date(2026, 2, 28), 1), (date(2026, 3, 1), 0),
                                (date(2024, 2, 29), 1)):
            with patch("apps.patients.views.timezone.localdate", return_value=today):
                self.assertEqual(self.client.get(self.minors_url).data["count"], expected)

    def test_guardian_registration_does_not_create_patient_or_professional(self):
        self.client.force_authenticate(None)
        response = self.client.post("/api/v1/auth/register/", {
            "username": "nova-responsavel", "password": "synthetic-strong-pass-472!",
            "first_name": "Pessoa", "last_name": "Fictícia",
            "email": "responsavel@example.invalid", "role": "guardian",
        })
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["role"], "guardian")
        self.assertFalse(Patient.objects.exists())
        self.assertFalse(GuardianProfile.objects.exists())
