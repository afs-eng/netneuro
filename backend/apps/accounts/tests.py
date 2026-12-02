from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase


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
