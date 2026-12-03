from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import IntegrityError, close_old_connections, connections, transaction
from django.test import TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from .models import Professional


def create_profile(username="schedule-owner", **kwargs):
    user = get_user_model().objects.create_user(username=username, role="professional")
    return Professional.objects.create(
        user=user, display_name="Profissional Fictícia",
        crp=f"00/{Professional.objects.count():06d}",
        specialty="Ansiedade", approach="TCC", **kwargs,
    )


class SchedulingPreferencesTests(APITestCase):
    def setUp(self):
        self.profile = create_profile()
        self.url = reverse("professional-scheduling")
        self.payload = {"revision": 0, "session_duration_minutes": 55, "break_minutes": 20}
        self.client.force_authenticate(self.profile.user)

    def test_unconfigured_has_no_assumed_defaults_and_is_not_cached(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {
            "revision": 0, "session_duration_minutes": None, "break_minutes": None,
        })
        self.assertIn("no-store", response["Cache-Control"])

    def test_configure_reload_update_and_no_op(self):
        response = self.client.patch(self.url, self.payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, self.payload | {"revision": 1})
        self.assertEqual(self.client.get(self.url).data, response.data)
        self.assertEqual(self.client.patch(self.url, response.data, format="json").data,
                         response.data)
        changed = self.payload | {
            "revision": 1, "session_duration_minutes": 60, "break_minutes": 30,
        }
        self.assertEqual(self.client.patch(self.url, changed, format="json").data,
                         changed | {"revision": 2})

    def test_every_integer_in_ranges_is_accepted(self):
        revision = 0
        for duration in range(50, 61):
            for interval in range(15, 31):
                response = self.client.patch(self.url, self.payload | {
                    "revision": revision, "session_duration_minutes": duration,
                    "break_minutes": interval,
                }, format="json")
                self.assertEqual(response.status_code, 200)
                revision = response.data["revision"]

    def test_invalid_missing_unknown_and_administrative_fields_are_rejected(self):
        for field, values in {
            "session_duration_minutes": [49, 61, 55.5, None, "", True],
            "break_minutes": [14, 31, 20.5, None, "", True],
            "revision": [-1, 0.5, None, True],
        }.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    response = self.client.patch(self.url, self.payload | {field: value},
                                                 format="json")
                    self.assertEqual(response.status_code, 400)
        for field in self.payload:
            response = self.client.patch(self.url, {
                key: value for key, value in self.payload.items() if key != field
            }, format="json")
            self.assertEqual(response.status_code, 400)
        for field in ("professional", "user", "id", "review_status", "is_staff"):
            self.assertEqual(self.client.patch(self.url, self.payload | {field: 1},
                                              format="json").status_code, 400)
        self.assertEqual(self.client.get(self.url).data["revision"], 0)

    def test_stale_version_cannot_overwrite_preferences(self):
        self.assertEqual(self.client.patch(self.url, self.payload, format="json").status_code, 200)
        response = self.client.patch(self.url, self.payload | {"break_minutes": 30}, format="json")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.client.get(self.url).data["break_minutes"], 20)

    def test_profile_publication_and_content_version_are_not_changed(self):
        self.profile.review_status = "approved"
        self.profile.crp_verified_at = timezone.now()
        self.profile.save()
        self.assertEqual(self.client.patch(self.url, self.payload, format="json").status_code, 200)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.review_status, "approved")
        self.assertEqual(self.profile.revision, 1)
        public = self.client.get(reverse("professional-detail", args=[self.profile.pk])).data
        self.assertNotIn("session_duration_minutes", public)
        self.assertNotIn("break_minutes", public)

    def test_other_profile_cannot_be_selected(self):
        other = create_profile("schedule-other")
        response = self.client.patch(f"{self.url}?professional={other.pk}", self.payload,
                                     format="json")
        self.assertEqual(response.status_code, 200)
        self.client.force_authenticate(other.user)
        self.assertEqual(self.client.get(self.url).data["revision"], 0)

    def test_access_denied_for_anonymous_patient_inactive_and_missing_profile(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.patch(self.url, self.payload, format="json").status_code, 403)
        patient = get_user_model().objects.create_user(username="schedule-patient", is_staff=True)
        self.client.force_authenticate(patient)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.patch(self.url, self.payload, format="json").status_code, 403)
        missing = get_user_model().objects.create_user(
            username="schedule-missing", role="professional"
        )
        self.client.force_authenticate(missing)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.patch(self.url, self.payload, format="json").status_code, 404)
        self.client.force_authenticate(user=None)
        self.profile.user.is_active = False
        self.profile.user.save()
        self.client.force_login(self.profile.user)
        self.assertEqual(self.client.patch(self.url, self.payload, format="json").status_code, 403)

    def test_suspended_can_read_but_cannot_edit(self):
        self.profile.review_status = "suspended"
        self.profile.save()
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(self.client.patch(self.url, self.payload, format="json").status_code, 403)

    def test_csrf_is_required_and_other_methods_are_not_allowed(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.profile.user)
        self.assertEqual(client.patch(self.url, self.payload, format="json").status_code, 403)
        token = client.get(reverse("auth-csrf")).data["csrfToken"]
        self.assertEqual(client.patch(self.url, self.payload, format="json",
                                      HTTP_X_CSRFTOKEN=token).status_code, 200)
        for method in ("post", "put", "delete"):
            self.assertEqual(getattr(self.client, method)(self.url).status_code, 405)

    def test_database_constraints_reject_invalid_durations(self):
        from .models import SchedulingPreferences

        for duration, interval in ((49, 15), (61, 15), (50, 14), (50, 31)):
            with self.assertRaises(IntegrityError), transaction.atomic():
                SchedulingPreferences.objects.create(
                    professional=self.profile, session_duration_minutes=duration,
                    break_minutes=interval,
                )


class SchedulingConcurrentTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_simultaneous_first_configuration_has_one_winner(self):
        profile = create_profile()
        ready = Barrier(2)

        def configure(interval):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(profile.user)
                ready.wait(timeout=10)
                return client.patch(reverse("professional-scheduling"), {
                    "revision": 0, "session_duration_minutes": 60, "break_minutes": interval,
                }, format="json").status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(configure, 15)
            second = pool.submit(configure, 30)
            self.assertEqual(sorted([first.result(timeout=15), second.result(timeout=15)]),
                             [200, 409])
