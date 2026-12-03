from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Professional


class ProfessionalAPITests(APITestCase):
    def create_professional(self, **overrides):
        number = Professional.objects.count() + 1
        user = get_user_model().objects.create_user(
            username=f"professional-{number}", role="professional", email=f"p{number}@example.com"
        )
        fields = {
            "user": user,
            "display_name": f"Profissional {number}",
            "crp": f"00/{number:06d}",
            "specialty": "Ansiedade",
            "approach": "TCC",
        }
        return Professional.objects.create(**(fields | overrides))

    def test_pending_and_suspended_profiles_are_not_public(self):
        pending = self.create_professional()
        suspended = self.create_professional(review_status="suspended")
        response = self.client.get(reverse("professional-list"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 0)
        for profile in (pending, suspended):
            url = reverse("professional-detail", args=[profile.pk])
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_approved_profile_requires_crp_verification(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.create_professional(review_status="approved")

    def test_public_profile_excludes_private_account_fields(self):
        profile = self.create_professional(
            review_status="approved", crp_verified_at=timezone.now()
        )
        response = self.client.get(reverse("professional-detail", args=[profile.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.data), {
            "id", "display_name", "crp", "specialty", "approach", "bio"
        })

    def test_inactive_user_profile_is_hidden(self):
        profile = self.create_professional(
            review_status="approved", crp_verified_at=timezone.now()
        )
        profile.user.is_active = False
        profile.user.save()
        response = self.client.get(reverse("professional-list"))
        self.assertEqual(response.data["count"], 0)

    def test_search_and_specialty_filter(self):
        self.create_professional(review_status="approved", crp_verified_at=timezone.now())
        url = reverse("professional-list")
        self.assertEqual(self.client.get(url, {"search": "TCC"}).data["count"], 1)
        self.assertEqual(self.client.get(url, {"specialty": "Relacionamentos"}).data["count"], 0)

    def test_public_api_cannot_create_or_approve_profiles(self):
        response = self.client.post(reverse("professional-list"), {
            "display_name": "Unauthorized", "review_status": "approved"
        })
        self.assertIn(response.status_code, (403, 405))
        self.assertEqual(Professional.objects.count(), 0)

    def test_own_profile_requires_professional_session(self):
        url = reverse("professional-self")
        self.assertEqual(self.client.get(url).status_code, 403)
        patient = get_user_model().objects.create_user(username="patient", is_staff=True)
        self.client.force_authenticate(patient)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_own_profile_includes_pending_status_but_only_own_data(self):
        own = self.create_professional()
        other = self.create_professional()
        self.client.force_authenticate(own.user)
        response = self.client.get(reverse("professional-self"), {"id": other.pk})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], own.pk)
        self.assertEqual(response.data["review_status"], "pending")
        self.assertIsNone(response.data["crp_verified_at"])
        self.assertNotIn("email", response.data)
        self.assertIn("no-store", response["Cache-Control"])

    def test_own_profile_is_read_only(self):
        own = self.create_professional()
        self.client.force_authenticate(own.user)
        response = self.client.patch(reverse("professional-self"), {"review_status": "approved"})
        self.assertEqual(response.status_code, 405)
        own.refresh_from_db()
        self.assertEqual(own.review_status, "pending")

    def test_professional_without_profile_gets_not_found(self):
        user = get_user_model().objects.create_user(username="without-profile", role="professional")
        self.client.force_authenticate(user)
        self.assertEqual(self.client.get(reverse("professional-self")).status_code, 404)

    def test_inactive_professional_cannot_read_own_profile(self):
        own = self.create_professional()
        own.user.is_active = False
        own.user.save()
        self.client.force_login(own.user)
        self.assertEqual(self.client.get(reverse("professional-self")).status_code, 403)
