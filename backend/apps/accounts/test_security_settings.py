import os
import runpy
from pathlib import Path
from unittest.mock import patch

import environ
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient


class CsrfSettingsTests(SimpleTestCase):
    def load_settings(self, debug, origins=None):
        # Executa a configuração real com ambiente inteiramente fictício, sem ler .env.
        environment = {
            "DJANGO_DEBUG": str(debug).lower(),
            "DJANGO_SECRET_KEY": "synthetic-settings-test-key-" + "x" * 64,
            "DATABASE_URL": "postgres://synthetic:synthetic@localhost/synthetic",
        }
        if origins is not None:
            environment["DJANGO_CSRF_TRUSTED_ORIGINS"] = origins
        path = Path(__file__).resolve().parents[2] / "config" / "settings.py"
        with patch.dict(os.environ, environment, clear=True), patch.object(environ.Env, "read_env"):
            return runpy.run_path(str(path))

    def test_development_defaults_trust_only_frontend_loopback_origins(self):
        settings = self.load_settings(debug=True)
        self.assertEqual(settings["CSRF_TRUSTED_ORIGINS"], [
            "http://localhost:3000", "http://127.0.0.1:3000",
        ])
        self.assertIn("django.middleware.csrf.CsrfViewMiddleware", settings["MIDDLEWARE"])

    def test_production_does_not_trust_development_origins_by_default(self):
        settings = self.load_settings(debug=False)
        self.assertEqual(settings["CSRF_TRUSTED_ORIGINS"], [])
        self.assertTrue(settings["CSRF_COOKIE_SECURE"])
        self.assertTrue(settings["SESSION_COOKIE_SECURE"])

    def test_explicit_origins_replace_defaults_in_both_environments(self):
        for debug in (True, False):
            settings = self.load_settings(debug=debug, origins="https://frontend.example.invalid")
            self.assertEqual(settings["CSRF_TRUSTED_ORIGINS"], ["https://frontend.example.invalid"])

    def test_explicit_empty_list_is_preserved(self):
        self.assertEqual(self.load_settings(debug=True, origins="")["CSRF_TRUSTED_ORIGINS"], [])

    def test_development_proxy_origin_reaches_registration_validation_with_csrf(self):
        settings = self.load_settings(debug=True)
        with override_settings(CSRF_TRUSTED_ORIGINS=settings["CSRF_TRUSTED_ORIGINS"]):
            for origin in ("http://localhost:3000", "http://127.0.0.1:3000"):
                client = APIClient(enforce_csrf_checks=True)
                token = client.get(reverse("auth-csrf")).data["csrfToken"]
                response = client.post(reverse("auth-register"), {}, format="json",
                                       HTTP_ORIGIN=origin, HTTP_HOST="127.0.0.1:8000",
                                       HTTP_X_CSRFTOKEN=token)
                # Payload vazio não cria conta: comprova que passou pelo CSRF até o serializer.
                self.assertEqual(response.status_code, 400)
                self.assertIn("username", response.data)

    def test_development_defaults_do_not_bypass_csrf_or_accept_other_origins(self):
        settings = self.load_settings(debug=True)
        with override_settings(CSRF_TRUSTED_ORIGINS=settings["CSRF_TRUSTED_ORIGINS"]):
            client = APIClient(enforce_csrf_checks=True)
            token = client.get(reverse("auth-csrf")).data["csrfToken"]
            missing_token = client.post(reverse("auth-register"), {}, format="json",
                                        HTTP_ORIGIN="http://localhost:3000",
                                        HTTP_HOST="127.0.0.1:8000")
            self.assertEqual(missing_token.status_code, 403)
            for origin in ("https://untrusted.invalid", "http://localhost:3001"):
                response = client.post(reverse("auth-register"), {}, format="json",
                                       HTTP_ORIGIN=origin, HTTP_HOST="127.0.0.1:8000",
                                       HTTP_X_CSRFTOKEN=token)
                self.assertEqual(response.status_code, 403)
