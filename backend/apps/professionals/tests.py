from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import IntegrityError, close_old_connections, connections, transaction
from django.test import TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from .forms import ProfessionalReviewForm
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

    def test_own_profile_cannot_approve_itself(self):
        own = self.create_professional()
        self.client.force_authenticate(own.user)
        response = self.client.patch(reverse("professional-self"), {"review_status": "approved"})
        self.assertEqual(response.status_code, 400)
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

    def test_owner_can_edit_and_revision_is_incremented(self):
        own = self.create_professional()
        other = self.create_professional()
        self.client.force_authenticate(own.user)
        response = self.client.patch(reverse("professional-self"), {
            "revision": 1, "display_name": "Nome Público Fictício", "specialty": "Relacionamentos",
            "approach": "Abordagem fictícia", "bio": "Apresentação fictícia.",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["revision"], 2)
        self.assertEqual(response.data["review_status"], "pending")
        self.assertEqual(response.data["bio"], "Apresentação fictícia.")
        other.refresh_from_db()
        self.assertEqual(other.bio, "")

    def test_editing_approved_profile_removes_it_from_public_catalog(self):
        own = self.create_professional(review_status="approved", crp_verified_at=timezone.now())
        self.client.force_authenticate(own.user)
        response = self.client.patch(reverse("professional-self"), {
            "revision": 1, "bio": "Nova apresentação fictícia.",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["review_status"], "pending")
        # O CRP não mudou: a conferência administrativa anterior não é apagada.
        self.assertIsNotNone(response.data["crp_verified_at"])
        self.assertEqual(self.client.get(reverse("professional-list")).data["count"], 0)
        self.assertEqual(self.client.get(reverse("professional-detail", args=[own.pk])).status_code,
                         404)

    def test_no_op_does_not_unpublish_or_increment_revision(self):
        own = self.create_professional(review_status="approved", crp_verified_at=timezone.now())
        self.client.force_authenticate(own.user)
        response = self.client.patch(reverse("professional-self"), {
            "revision": 1, "bio": "",
        }, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["review_status"], "approved")
        self.assertEqual(response.data["revision"], 1)

    def test_stale_or_missing_revision_cannot_overwrite_new_content(self):
        own = self.create_professional()
        self.client.force_authenticate(own.user)
        url = reverse("professional-self")
        self.assertEqual(self.client.patch(url, {"bio": "Sem versão"}).status_code, 400)
        self.assertEqual(self.client.patch(url, {"revision": 1, "bio": "Atual"}).status_code, 200)
        response = self.client.patch(url, {"revision": 1, "bio": "Antiga"})
        self.assertEqual(response.status_code, 409)
        own.refresh_from_db()
        self.assertEqual(own.bio, "Atual")

    def test_profile_edit_rejects_unknown_admin_fields_and_invalid_text(self):
        own = self.create_professional()
        self.client.force_authenticate(own.user)
        url = reverse("professional-self")
        for field in ("user", "id", "crp", "review_status", "crp_verified_at", "is_staff"):
            self.assertEqual(self.client.patch(url, {"revision": 1, field: "invalid"}).status_code,
                             400)
        for field, value in (("display_name", " "), ("specialty", ""), ("bio", "x" * 2001)):
            self.assertEqual(self.client.patch(url, {"revision": 1, field: value}).status_code, 400)
        own.refresh_from_db()
        self.assertEqual(own.bio, "")

    def test_suspended_profile_cannot_edit_or_resume_itself(self):
        own = self.create_professional(review_status="suspended")
        self.client.force_authenticate(own.user)
        response = self.client.patch(reverse("professional-self"), {"revision": 1, "bio": "Nova"})
        self.assertEqual(response.status_code, 403)
        own.refresh_from_db()
        self.assertEqual(own.review_status, "suspended")
        self.assertEqual(own.bio, "")

    def test_patient_and_anonymous_cannot_edit_professional(self):
        url = reverse("professional-self")
        self.assertEqual(self.client.patch(url, {"revision": 1, "bio": "Nova"}).status_code, 403)
        patient = get_user_model().objects.create_user(username="patient-edit", is_staff=True)
        self.client.force_authenticate(patient)
        self.assertEqual(self.client.patch(url, {"revision": 1, "bio": "Nova"}).status_code, 403)

    def test_profile_edit_requires_csrf_for_session_authentication(self):
        own = self.create_professional()
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(own.user)
        payload = {"revision": 1, "bio": "Apresentação fictícia com CSRF."}
        url = reverse("professional-self")
        self.assertEqual(client.patch(url, payload, format="json").status_code, 403)
        token = client.get(reverse("auth-csrf")).data["csrfToken"]
        self.assertEqual(client.patch(url, payload, format="json",
                                      HTTP_X_CSRFTOKEN=token).status_code, 200)

    def test_admin_form_rejects_review_of_stale_profile(self):
        own = self.create_professional()
        data = {
            "user": own.user_id, "display_name": own.display_name, "crp": own.crp,
            "specialty": own.specialty, "approach": own.approach, "bio": "Texto anterior",
            "review_status": "approved", "crp_verified_at": timezone.now(),
            "reviewed_revision": 1,
        }
        self.client.force_authenticate(own.user)
        self.assertEqual(self.client.patch(reverse("professional-self"), {
            "revision": 1, "bio": "Texto mais recente",
        }).status_code, 200)
        own.refresh_from_db()
        form = ProfessionalReviewForm(data=data, instance=own)
        self.assertFalse(form.is_valid())
        self.assertIn("O perfil mudou", str(form.non_field_errors()))
        own.refresh_from_db()
        self.assertEqual(own.bio, "Texto mais recente")
        self.assertEqual(own.review_status, "pending")

    def test_admin_approval_publishes_and_invalidates_old_editor_version(self):
        own = self.create_professional()
        administrator = get_user_model().objects.create_superuser(
            username="synthetic-admin", email="admin@example.invalid", password="Ficticia-456!"
        )
        self.client.force_login(administrator)
        url = reverse("admin:professionals_professional_change", args=[own.pk])
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'name="reviewed_revision"')
        now = timezone.localtime()
        data = {
            "user": own.user_id, "display_name": own.display_name, "crp": own.crp,
            "specialty": own.specialty, "approach": own.approach, "bio": "",
            "review_status": "approved", "crp_verified_at_0": now.strftime("%Y-%m-%d"),
            "crp_verified_at_1": now.strftime("%H:%M:%S"), "reviewed_revision": 1, "_save": "Save",
            "reason": "Conferência administrativa fictícia.",
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302)
        own.refresh_from_db()
        self.assertEqual(own.review_status, "approved")
        self.assertEqual(own.revision, 2)
        self.assertEqual(own.reviews.get().actor, administrator)
        self.assertEqual(self.client.get(reverse("professional-list")).data["count"], 1)
        self.client.force_authenticate(own.user)
        self.assertEqual(self.client.patch(reverse("professional-self"), {
            "revision": 1, "bio": "Editor anterior à revisão",
        }).status_code, 409)
        # Aprovar uma versão antiga não pode substituir o texto alterado após a revisão.
        self.client.force_authenticate(user=None)
        self.client.force_login(administrator)
        data["reviewed_revision"] = 1
        self.assertEqual(self.client.post(url, data).status_code, 200)
        own.refresh_from_db()
        self.assertEqual(own.revision, 2)

    def test_admin_can_create_new_profile_without_revision_token(self):
        administrator = get_user_model().objects.create_superuser(username="form-admin")
        self.client.force_login(administrator)
        self.assertEqual(self.client.get(reverse("admin:professionals_professional_add")).status_code,
                         200)
        user = get_user_model().objects.create_user(username="new-profile", role="professional")
        form = ProfessionalReviewForm(data={
            "user": user.pk, "display_name": "Novo perfil", "crp": "00/999999",
            "specialty": "Ansiedade", "approach": "TCC", "review_status": "pending",
        })
        self.assertTrue(form.is_valid(), form.errors)


class ProfessionalConcurrentEditTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_simultaneous_edits_only_allow_one_writer_per_revision(self):
        user = get_user_model().objects.create_user(username="concurrent", role="professional")
        profile = Professional.objects.create(
            user=user, display_name="Concorrência Fictícia", crp="00/123456",
            specialty="Ansiedade", approach="TCC",
        )
        ready = Barrier(2)

        def edit(bio):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(user)
                ready.wait(timeout=10)
                return client.patch(reverse("professional-self"), {
                    "revision": 1, "bio": bio,
                }, format="json").status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(edit, "Versão A fictícia")
            second = pool.submit(edit, "Versão B fictícia")
            statuses = [first.result(timeout=15), second.result(timeout=15)]
        self.assertEqual(sorted(statuses), [200, 409])
        profile.refresh_from_db()
        self.assertEqual(profile.revision, 2)
        self.assertIn(profile.bio, ("Versão A fictícia", "Versão B fictícia"))
