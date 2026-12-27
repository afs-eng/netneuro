import os
import runpy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import environ
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.test import Client, SimpleTestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient


class CsrfSettingsTests(SimpleTestCase):
    def load_settings(self, debug, origins=None, extra=None):
        # Executa a configuração real com ambiente inteiramente fictício, sem ler .env.
        environment = {
            "DJANGO_DEBUG": str(debug).lower(),
            "DJANGO_SECRET_KEY": "synthetic-settings-test-key-" + "x" * 64,
            "DATABASE_URL": "postgres://synthetic:synthetic@localhost/synthetic",
        }
        if origins is not None:
            environment["DJANGO_CSRF_TRUSTED_ORIGINS"] = origins
        environment.update(extra or {})
        path = Path(__file__).resolve().parents[2] / "config" / "settings.py"
        with patch.dict(os.environ, environment, clear=True), patch.object(environ.Env, "read_env"):
            return runpy.run_path(str(path))

    def test_brevo_requires_sender_and_no_smtp(self):
        extra = {'NETNEURO_MAIL_ENABLED': 'true', 'BREVO_API_KEY': 'synthetic'}
        with self.assertRaises(ImproperlyConfigured):
            self.load_settings(False, extra=extra)
        extra['DEFAULT_FROM_EMAIL'] = 'test@example.invalid'
        config = self.load_settings(False, extra=extra)
        self.assertEqual(config['EMAIL_BACKEND'], 'apps.accounts.brevo.BrevoBackend')
        self.assertFalse(config['MAIL_IN_WEB'])
        hosted = {**self.sandbox_environment(), **extra}
        config = self.load_settings(False, extra=hosted)
        self.assertTrue(config['MAIL_IN_WEB'])
        self.assertFalse(config['CELERY_BEAT_SCHEDULE'])
        hosted['NETNEURO_MAIL_IN_WEB'] = 'false'
        config = self.load_settings(False, extra=hosted)
        self.assertFalse(config['MAIL_IN_WEB'])
        self.assertIn('mail', config['CELERY_BEAT_SCHEDULE'])

    def test_development_defaults_trust_only_frontend_loopback_origins(self):
        settings = self.load_settings(debug=True)
        self.assertEqual(settings["CSRF_TRUSTED_ORIGINS"], [
            "http://localhost:3000", "http://127.0.0.1:3000",
        ])
        self.assertIn("django.middleware.csrf.CsrfViewMiddleware", settings["MIDDLEWARE"])

    def test_paypal_sandbox_credentials_are_optional_and_do_not_enable_bookings(self):
        for debug in (True, False):
            defaults = self.load_settings(debug=debug)
            self.assertEqual(defaults["PAYPAL_SANDBOX_CLIENT_ID"], "")
            self.assertEqual(defaults["PAYPAL_SANDBOX_CLIENT_SECRET"], "")
            configured = self.load_settings(debug=debug, extra={
                "PAYPAL_SANDBOX_CLIENT_ID": " synthetic-client-id ",
                "PAYPAL_SANDBOX_CLIENT_SECRET": " synthetic-client-secret ",
            })
            self.assertEqual(configured["PAYPAL_SANDBOX_CLIENT_ID"], "synthetic-client-id")
            self.assertEqual(configured["PAYPAL_SANDBOX_CLIENT_SECRET"], "synthetic-client-secret")
            self.assertEqual(configured["BOOKINGS_ENABLED"], debug)
            self.assertEqual(configured["CLINICAL_DRAFTS_ENABLED"], debug)

    def sandbox_environment(self):
        return {
            "NETNEURO_HOMOLOGATION": "true",
            "PAYPAL_SANDBOX_CLIENT_ID": "synthetic-id",
            "PAYPAL_SANDBOX_CLIENT_SECRET": "synthetic-secret",
            "PAYPAL_SANDBOX_MERCHANT_ID": "SYNTHETICSELLER",
            "PAYPAL_SANDBOX_RETURN_ORIGIN": "https://synthetic-web.vercel.app",
            "PAYPAL_SANDBOX_WEBHOOK_ID": "synthetic-webhook",
            "DJANGO_CSRF_TRUSTED_ORIGINS": "https://synthetic-web.vercel.app",
            "DJANGO_TRUST_PROXY_SSL_HEADER": "true",
        }

    def test_asaas_is_opt_in_and_does_not_replace_paypal_or_enable_clinical_access(self):
        for debug in (True, False):
            defaults = self.load_settings(debug=debug)
            self.assertFalse(defaults["ASAAS_SANDBOX_ENABLED"])
            self.assertEqual(defaults["ASAAS_SANDBOX_API_KEY"], "")
            configured = self.load_settings(debug=debug, extra={
                "ASAAS_SANDBOX_ENABLED": "true",
                "ASAAS_SANDBOX_API_KEY": "$aact_hmlg_synthetic-key",
                "aact_hmlg_synthetic-key": "must-not-be-resolved",
            })
            self.assertTrue(configured["ASAAS_SANDBOX_ENABLED"])
            self.assertEqual(configured["ASAAS_SANDBOX_API_KEY"], "$aact_hmlg_synthetic-key")
            self.assertEqual(configured["PAYPAL_SANDBOX_CLIENT_ID"], "")
            self.assertEqual(configured["BOOKINGS_ENABLED"], debug)
            self.assertEqual(configured["CLINICAL_DRAFTS_ENABLED"], debug)

    def test_explicit_hosted_sandbox_keeps_clinical_and_security_guards(self):
        configured = self.load_settings(debug=False, extra=self.sandbox_environment())
        self.assertTrue(configured["BOOKINGS_ENABLED"])
        self.assertFalse(configured["CLINICAL_DRAFTS_ENABLED"])
        self.assertFalse(configured["DEBUG"])
        self.assertTrue(configured["SESSION_COOKIE_SECURE"])
        self.assertTrue(configured["CSRF_COOKIE_SECURE"])
        self.assertTrue(configured["SECURE_SSL_REDIRECT"])

    def test_hosted_asaas_opt_in_preserves_security_and_paypal(self):
        environment = {**self.sandbox_environment(), "ASAAS_SANDBOX_ENABLED": "true",
                       "ASAAS_SANDBOX_API_KEY": "$aact_hmlg_synthetic-key",
                       "ASAAS_SANDBOX_CUSTOMER_ID": "cus_synthetic"}
        config = self.load_settings(False, extra=environment)
        self.assertFalse(config['DEBUG'])
        self.assertFalse(config['CLINICAL_DRAFTS_ENABLED'])
        self.assertTrue(config['BOOKINGS_ENABLED'])
        self.assertTrue(config['SESSION_COOKIE_SECURE'])
        self.assertTrue(config['CSRF_COOKIE_SECURE'])
        self.assertEqual(config['PAYPAL_SANDBOX_CLIENT_ID'], 'synthetic-id')
        for field, value in (("ASAAS_SANDBOX_API_KEY", ""),
                             ("ASAAS_SANDBOX_API_KEY", "$aact_prod_sensitive"),
                             ("ASAAS_SANDBOX_API_KEY", "$aact_hmlg_invalid key")):
            with self.subTest(field=field, length=len(value)):
                with self.assertRaises(ImproperlyConfigured) as caught:
                    self.load_settings(False, extra={**environment, field: value})
                self.assertNotIn('sensitive', str(caught.exception))
                self.assertNotIn(value or 'never-print-secret', str(caught.exception))
        # O cliente compartilhado legado não é mais pré-requisito nem destino de novas cobranças.
        config = self.load_settings(False, extra={**environment, 'ASAAS_SANDBOX_CUSTOMER_ID': ''})
        self.assertTrue(config['ASAAS_SANDBOX_ENABLED'])

    def test_incomplete_or_insecure_hosted_sandbox_fails_without_exposing_values(self):
        for field, value in (
            ("PAYPAL_SANDBOX_CLIENT_SECRET", ""), ("PAYPAL_SANDBOX_WEBHOOK_ID", ""),
            ("PAYPAL_SANDBOX_RETURN_ORIGIN", "http://synthetic-web.vercel.app"),
            ("PAYPAL_SANDBOX_RETURN_ORIGIN", "https://synthetic-web.vercel.app/"),
            ("PAYPAL_SANDBOX_RETURN_ORIGIN", "https://other-preview.vercel.app"),
            ("PAYPAL_SANDBOX_RETURN_ORIGIN", "https://synthetic-secret@invalid/"),
            ("DJANGO_TRUST_PROXY_SSL_HEADER", "false"),
        ):
            with self.subTest(field=field), self.assertRaises(ImproperlyConfigured) as caught:
                self.load_settings(debug=False, extra={**self.sandbox_environment(), field: value})
            self.assertNotIn("synthetic-secret", str(caught.exception))
        with self.assertRaises(ImproperlyConfigured):
            self.load_settings(debug=True, extra=self.sandbox_environment())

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

    def test_hosted_settings_do_not_enable_clinical_module_or_trust_proxy_implicitly(self):
        settings = self.load_settings(debug=False, extra={
            "RENDER_EXTERNAL_HOSTNAME": "synthetic-api.onrender.com",
            "DJANGO_ALLOWED_HOSTS": "api.example.invalid",
        })
        self.assertEqual(settings["ALLOWED_HOSTS"], [
            "api.example.invalid", "synthetic-api.onrender.com",
        ])
        self.assertIsNone(settings["SECURE_PROXY_SSL_HEADER"])
        self.assertFalse(settings["CLINICAL_DRAFTS_ENABLED"])
        self.assertTrue(settings["SECURE_SSL_REDIRECT"])
        self.assertIsNone(settings.get("SESSION_COOKIE_DOMAIN"))

    def test_proxy_trust_is_explicit_and_static_storage_is_production_only(self):
        production = self.load_settings(debug=False, extra={
            "DJANGO_TRUST_PROXY_SSL_HEADER": "true",
        })
        self.assertEqual(production["SECURE_PROXY_SSL_HEADER"],
                         ("HTTP_X_FORWARDED_PROTO", "https"))
        self.assertEqual(production["MIDDLEWARE"][1], "whitenoise.middleware.WhiteNoiseMiddleware")
        self.assertEqual(production["STORAGES"]["staticfiles"]["BACKEND"],
                         "whitenoise.storage.CompressedManifestStaticFilesStorage")
        development = self.load_settings(debug=True)
        self.assertNotIn("whitenoise.middleware.WhiteNoiseMiddleware", development["MIDDLEWARE"])

    def test_production_static_assets_are_collected_and_served_without_serving_uploads(self):
        production = self.load_settings(debug=False)
        with TemporaryDirectory() as static_root, override_settings(
            DEBUG=False, STATIC_ROOT=static_root, STORAGES=production["STORAGES"],
            MIDDLEWARE=production["MIDDLEWARE"], SECURE_SSL_REDIRECT=False,
        ):
            call_command("collectstatic", interactive=False, verbosity=0, stdout=StringIO())
            self.assertTrue((Path(static_root) / "staticfiles.json").is_file())
            client = Client()
            response = client.get("/static/admin/css/base.css")
            self.assertEqual(response.status_code, 200)
            self.assertIn("text/css", response["Content-Type"])
            response.close()
            self.assertEqual(client.get("/media/synthetic-document.pdf").status_code, 404)

    def test_hosted_proxy_csrf_requires_exact_frontend_origin_and_token(self):
        production = self.load_settings(debug=False, origins="https://synthetic-web.vercel.app",
                                        extra={"DJANGO_TRUST_PROXY_SSL_HEADER": "true"})
        with override_settings(
            SECURE_SSL_REDIRECT=True, SECURE_PROXY_SSL_HEADER=production["SECURE_PROXY_SSL_HEADER"],
            CSRF_TRUSTED_ORIGINS=production["CSRF_TRUSTED_ORIGINS"],
            ALLOWED_HOSTS=["synthetic-api.onrender.com"],
        ):
            client = APIClient(enforce_csrf_checks=True)
            headers = {"HTTP_HOST": "synthetic-api.onrender.com", "HTTP_X_FORWARDED_PROTO": "https"}
            token = client.get(reverse("auth-csrf"), **headers).data["csrfToken"]
            response = client.post(reverse("auth-register"), {}, format="json", **headers,
                                   HTTP_ORIGIN="https://synthetic-web.vercel.app",
                                   HTTP_X_CSRFTOKEN=token)
            self.assertEqual(response.status_code, 400)
            self.assertIn("email", response.data)
            self.assertIn("password", response.data)
            self.assertEqual(client.post(reverse("auth-register"), {}, format="json", **headers,
                                         HTTP_ORIGIN="https://synthetic-web.vercel.app").status_code,
                             403)
            self.assertEqual(client.post(reverse("auth-register"), {}, format="json", **headers,
                                         HTTP_ORIGIN="https://other-preview.vercel.app",
                                         HTTP_X_CSRFTOKEN=token).status_code, 403)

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
                self.assertIn("email", response.data)
                self.assertIn("password", response.data)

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
