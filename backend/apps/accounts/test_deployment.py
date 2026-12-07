from unittest.mock import patch

from django.db import OperationalError
from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase


class ReadinessTests(APITestCase):
    def test_readiness_checks_database_without_exposing_connection_details(self):
        response = self.client.get(reverse("readiness"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"status": "ok"})
        self.assertIn("no-store", response["Cache-Control"])

    def test_database_failure_is_generic_and_not_a_cached_success(self):
        with patch("apps.accounts.views.connection.cursor", side_effect=OperationalError(
            "synthetic-database-connection-private-detail",
        )):
            response = self.client.get(reverse("readiness"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data, {"status": "unavailable"})
        self.assertNotIn("synthetic-database", str(response.data))
        self.assertIn("no-store", response["Cache-Control"])

    @override_settings(SECURE_SSL_REDIRECT=True, SECURE_PROXY_SSL_HEADER=None)
    def test_http_health_probe_does_not_hide_database_failure_behind_https_redirect(self):
        with patch("apps.accounts.views.connection.cursor", side_effect=OperationalError):
            self.assertEqual(self.client.get(reverse("readiness")).status_code, 503)
        self.assertEqual(self.client.get(reverse("current-user")).status_code, 301)

    @override_settings(SECURE_SSL_REDIRECT=True,
                       SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"))
    def test_forwarded_https_avoids_redirect_loop_but_does_not_bypass_authentication(self):
        response = self.client.get(reverse("current-user"), HTTP_X_FORWARDED_PROTO="https")
        self.assertEqual(response.status_code, 403)
