from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase

from apps.professionals.models import Professional


class AccountAPITests(APITestCase):
    def test_health_is_public(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "ok")

    def test_current_user_requires_authentication(self):
        self.assertEqual(self.client.get(reverse("current-user")).status_code, 403)

    def test_current_user_does_not_expose_password_or_admin_flags(self):
        user = get_user_model().objects.create_user(username="patient", password="example-pass")
        self.client.force_authenticate(user)
        response = self.client.get(reverse("current-user"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["role"], "patient")
        self.assertNotIn("password", response.data)
        self.assertNotIn("is_superuser", response.data)

    def test_current_user_is_read_only(self):
        user = get_user_model().objects.create_user(username="patient", password="example-pass")
        self.client.force_authenticate(user)
        response = self.client.patch(reverse("current-user"), {"role": "professional"})
        self.assertEqual(response.status_code, 405)
        user.refresh_from_db()
        self.assertEqual(user.role, "patient")


class SessionAuthTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = APIClient(enforce_csrf_checks=True)
        self.payload = {
            "username": "aurora_test",
            "password": "Ficticia-longa-482!",
            "first_name": "Aurora",
            "last_name": "Teste",
            "email": "aurora@example.invalid",
            "role": "patient",
        }

    def csrf(self):
        response = self.client.get(reverse("auth-csrf"))
        self.assertEqual(response.status_code, 200)
        return {"HTTP_X_CSRFTOKEN": response.data["csrfToken"]}

    def register(self, payload=None):
        return self.client.post(
            reverse("auth-register"), payload or self.payload, format="json", **self.csrf()
        )

    def test_register_hashes_password_and_does_not_log_in(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        user = get_user_model().objects.get(username=self.payload["username"])
        self.assertTrue(user.check_password(self.payload["password"]))
        self.assertNotEqual(user.password, self.payload["password"])
        self.assertFalse(user.is_staff)
        self.assertNotIn("password", response.data)
        self.assertEqual(self.client.get(reverse("current-user")).status_code, 403)

    def test_csrf_required_even_when_anonymous(self):
        for name in ("auth-register", "auth-login", "auth-logout"):
            response = self.client.post(reverse(name), self.payload, format="json")
            self.assertEqual(response.status_code, 403)
        self.assertFalse(get_user_model().objects.exists())

    def test_professional_registration_is_pending_and_not_public(self):
        payload = {**self.payload, "role": "professional", "crp": "06/123456",
                   "specialty": "Ansiedade", "approach": "Terapia cognitiva"}
        self.assertEqual(self.register(payload).status_code, 201)
        professional = Professional.objects.get()
        self.assertEqual(professional.review_status, "pending")
        self.assertIsNone(professional.crp_verified_at)
        response = self.client.get(reverse("professional-list"))
        self.assertEqual(response.data["count"], 0)

    def test_rejects_privileged_and_unknown_fields(self):
        for field in ("is_staff", "is_superuser", "review_status", "crp_verified_at"):
            with self.subTest(field=field):
                self.assertEqual(self.register({**self.payload, field: True}).status_code, 400)
        self.assertEqual(self.register({**self.payload, "role": "admin"}).status_code, 400)
        self.assertFalse(get_user_model().objects.exists())

    def test_validation_and_duplicate_username(self):
        self.assertEqual(self.register({**self.payload, "password": "123"}).status_code, 400)
        self.assertEqual(self.register({**self.payload, "email": "invalid"}).status_code, 400)
        self.assertEqual(self.register({**self.payload, "role": "professional"}).status_code, 400)
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.register().status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_duplicate_crp_does_not_leave_orphan_user(self):
        payload = {**self.payload, "role": "professional", "crp": "06/123456",
                   "specialty": "Ansiedade", "approach": "Terapia cognitiva"}
        self.assertEqual(self.register(payload).status_code, 201)
        self.assertEqual(self.register({**payload, "username": "another"}).status_code, 400)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_login_reload_logout_and_csrf_rotation(self):
        self.register()
        old_token = self.csrf()["HTTP_X_CSRFTOKEN"]
        response = self.client.post(reverse("auth-login"), {
            "username": self.payload["username"], "password": self.payload["password"],
        }, format="json", HTTP_X_CSRFTOKEN=old_token)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cookies["sessionid"]["httponly"])
        self.assertEqual(self.client.get(reverse("current-user")).data["email"],
                         self.payload["email"])
        self.assertEqual(self.client.post(reverse("auth-logout"), {}, format="json",
                                         HTTP_X_CSRFTOKEN=old_token).status_code, 403)
        self.assertEqual(self.client.post(reverse("auth-logout"), {}, format="json",
                                         **self.csrf()).status_code, 204)
        self.assertEqual(self.client.get(reverse("current-user")).status_code, 403)

    def test_invalid_and_inactive_logins_have_same_error(self):
        self.register()
        user = get_user_model().objects.get()
        user.is_active = False
        user.save()
        responses = []
        for username in (user.username, "does-not-exist"):
            response = self.client.post(reverse("auth-login"), {
                "username": username, "password": self.payload["password"],
            }, format="json", **self.csrf())
            self.assertEqual(response.status_code, 400)
            responses.append(response.data)
        self.assertEqual(*responses)

    def test_cross_origin_post_is_rejected(self):
        response = self.client.post(reverse("auth-register"), self.payload, format="json",
                                    HTTP_ORIGIN="https://untrusted.invalid", **self.csrf())
        self.assertEqual(response.status_code, 403)

    def test_login_is_throttled(self):
        cache.clear()
        try:
            for _ in range(10):
                response = self.client.post(reverse("auth-login"), {
                    "username": "missing", "password": "incorrect",
                }, format="json", HTTP_X_FORWARDED_FOR=f"192.0.2.{_ + 1}", **self.csrf())
                self.assertEqual(response.status_code, 400)
            response = self.client.post(reverse("auth-login"), {
                "username": "missing", "password": "incorrect",
            }, format="json", **self.csrf())
            self.assertEqual(response.status_code, 429)
        finally:
            cache.clear()

    def test_auth_responses_are_not_cacheable(self):
        response = self.client.get(reverse("auth-csrf"))
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("no-store", self.register()["Cache-Control"])
        self.assertIn("no-store", self.client.get(reverse("current-user"))["Cache-Control"])

    def test_malformed_registration_returns_validation_error(self):
        response = self.client.post(reverse("auth-register"), ["invalid"], format="json",
                                    **self.csrf())
        self.assertEqual(response.status_code, 400)

    def test_logout_does_not_accept_get(self):
        self.assertEqual(self.client.get(reverse("auth-logout")).status_code, 405)

    @override_settings(CSRF_TRUSTED_ORIGINS=["http://localhost:3000"])
    def test_explicitly_trusted_frontend_origin_is_accepted(self):
        response = self.client.post(reverse("auth-register"), self.payload, format="json",
                                    HTTP_HOST="127.0.0.1", HTTP_ORIGIN="http://localhost:3000",
                                    **self.csrf())
        self.assertEqual(response.status_code, 201)
