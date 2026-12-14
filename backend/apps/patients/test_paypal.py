import json
from datetime import timedelta
from io import BytesIO, StringIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from . import test_bookings
from .models import Consultation, PaymentReceipt
from .paypal import PayPalClient, PayPalUnavailable


@override_settings(PAYPAL_SANDBOX_CLIENT_ID="synthetic-id",
                   PAYPAL_SANDBOX_CLIENT_SECRET="synthetic-secret",
                   PAYPAL_SANDBOX_MERCHANT_ID="SYNTHETICSELLER",
                   PAYPAL_SANDBOX_RETURN_ORIGIN="http://localhost:3000")
class PayPalTests(APITestCase):
    setUp = test_bookings.BookingTests.setUp
    reserve = test_bookings.BookingTests.reserve

    @patch('apps.patients.paypal.build_opener')
    def test_checkout_diagnostics_redact_provider_data(self, opener):
        pk = self.reserve().data['id']
        for stage, status in [('oauth', 401), ('create_order', 422)]:
            error = HTTPError('private', status, 'private', {}, BytesIO(b'private'))
            opener.return_value.open.side_effect = (
                [error] if stage == 'oauth' else [BytesIO(b'{"access_token":"private"}'), error]
            )
            with self.assertLogs('apps.patients.paypal', level='WARNING') as logs:
                response = self.client.post(f'{self.url}{pk}/checkout/', {})
            self.assertEqual(response.status_code, 503)
            self.assertEqual([r.getMessage() for r in logs.records],
                             [f'paypal_sandbox stage={stage} reason=http_{status}'])
            self.assertNotIn(b'private', response.content)
            self.assertFalse(PaymentReceipt.objects.exists())

    def order(self, row, status="APPROVED"):
        return {"id": "SYNTHETICORDER1", "intent": "CAPTURE", "status": status,
                "purchase_units": [{
                    "custom_id": str(row.checkout_reference),
                    "amount": {"value": "100.00", "currency_code": "BRL"},
                    "payee": {"merchant_id": "SYNTHETICSELLER"},
                    "payments": {"captures": [{
                        "id": "SYNTHETICCAPTURE1", "status": "COMPLETED",
                        "amount": {"value": "100.00", "currency_code": "BRL"},
                        "create_time": timezone.now().isoformat(),
                    }]},
                }], "links": [{"rel": "payer-action", "href":
                    "https://www.sandbox.paypal.com/checkoutnow?token=SYNTHETICORDER1"}]}

    def start_checkout(self):
        row = Consultation.objects.get(pk=self.reserve().data["id"])
        self.response = self.order(row)
        response = self.client.post(f"{self.url}{row.pk}/checkout/", {})
        self.assertEqual(response.status_code, 200, response.data)
        return row

    @patch("apps.patients.paypal.PayPalClient.request")
    def test_checkout_capture_and_repeated_verification(self, request):
        self.link.delete()
        request.side_effect = lambda *args, **kwargs: self.response
        row = self.start_checkout()
        row.refresh_from_db()
        self.assertEqual(row.status, "reserved")
        self.assertFalse(PaymentReceipt.objects.exists())
        self.response["status"] = "COMPLETED"
        url = f"{self.url}{row.pk}/verify-payment/"
        response = self.client.post(url, {})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], "confirmed")
        self.assertEqual(self.client.post(url, {}).status_code, 200)
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        self.assertEqual(self.client.post(url, {"status": "COMPLETED"}).status_code, 400)
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.get(self.url).data["count"], 1)
        self.assertEqual(self.client.get("/api/v1/me/professional/care-relationships/")
                         .data["count"], 0)

    @patch("apps.patients.paypal.PayPalClient.request")
    def test_capture_is_server_side_and_uses_stable_idempotency_key(self, request):
        def respond(method, path, **kwargs):
            if path.endswith("/capture"):
                self.response["status"] = "COMPLETED"
            return self.response
        request.side_effect = respond
        row = self.start_checkout()
        response = self.client.post(f"{self.url}{row.pk}/verify-payment/", {})
        self.assertEqual(response.status_code, 200, response.data)
        captures = [call for call in request.call_args_list if call.args[1].endswith("/capture")]
        self.assertEqual(len(captures), 1)
        self.assertTrue(captures[0].kwargs["request_id"])

    @patch("apps.patients.paypal.PayPalClient.request")
    def test_wrong_recipient_amount_reference_and_unapproved_never_confirm(self, request):
        request.side_effect = lambda *args, **kwargs: self.response
        row = self.start_checkout()
        url = f"{self.url}{row.pk}/verify-payment/"
        for field, value in (("custom_id", "wrong"), ("payee", {"merchant_id": "OTHER"}),
                             ("amount", {"value": "1.00", "currency_code": "BRL"})):
            self.response = self.order(row, "COMPLETED")
            self.response["purchase_units"][0][field] = value
            self.assertEqual(self.client.post(url, {}).status_code, 409)
        self.response = self.order(row, "CREATED")
        self.assertEqual(self.client.post(url, {}).status_code, 409)
        self.assertFalse(PaymentReceipt.objects.exists())

    @patch("apps.patients.paypal.PayPalClient.request")
    def test_expiry_blocks_capture_and_late_receipt_requires_review(self, request):
        request.side_effect = lambda *args, **kwargs: self.response
        row = self.start_checkout()
        row.expires_at = timezone.now() - timedelta(seconds=1)
        row.save()
        response = self.client.post(f"{self.url}{row.pk}/verify-payment/", {})
        self.assertEqual(response.status_code, 409)
        self.assertFalse(any(c.args[1].endswith("/capture") for c in request.call_args_list))
        self.response = self.order(row, "COMPLETED")
        response = self.client.post(f"{self.url}{row.pk}/verify-payment/", {})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["needs_review"])
        self.assertEqual(PaymentReceipt.objects.get().result, "review")

    @patch("apps.patients.paypal.PayPalClient.request")
    def test_configuration_authorization_and_checkout_redirect_allowlist(self, request):
        with override_settings(PAYPAL_SANDBOX_CLIENT_ID=""):
            response = self.reserve()
            self.assertEqual(self.client.post(f"{self.url}{response.data['id']}/checkout/", {})
                             .status_code, 503)
        request.assert_not_called()
        row = Consultation.objects.get()
        self.response = self.order(row)
        self.response["links"][0]["href"] = "https://www.paypal.com/checkoutnow?token=LIVE"
        request.side_effect = lambda *args, **kwargs: self.response
        self.assertEqual(self.client.post(f"{self.url}{row.pk}/checkout/", {}).status_code, 409)
        self.client.force_authenticate(self.professional.user)
        response = self.client.post(f"{self.url}{row.pk}/verify-payment/", {})
        self.assertEqual(response.status_code, 403)

    @patch("apps.patients.paypal.PayPalClient.request")
    @override_settings(PAYPAL_SANDBOX_WEBHOOK_ID="synthetic-webhook-id")
    def test_webhook_checks_signature_and_reloads_order_instead_of_trusting_event(self, request):
        def respond(method, path, **kwargs):
            if path.endswith("verify-webhook-signature"):
                self.assertIn(b'"webhook_event":', kwargs["raw"])
                return {"verification_status": "SUCCESS"}
            return self.response
        request.side_effect = respond
        row = self.start_checkout()
        self.response["status"] = "COMPLETED"
        url = "/api/v1/payments/paypal/sandbox/webhook/"
        event = {"id": "SYNTHETICEVENT", "event_type": "PAYMENT.CAPTURE.COMPLETED",
                 "resource": {"amount": {"value": "0.01"}, "supplementary_data": {
                     "related_ids": {"order_id": "SYNTHETICORDER1"}}}}
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(url, event, format="json").status_code, 403)
        headers = {"HTTP_PAYPAL_" + key: "synthetic-header" for key in (
            "TRANSMISSION_ID", "TRANSMISSION_TIME", "CERT_URL", "AUTH_ALGO", "TRANSMISSION_SIG",
        )}
        for _ in range(2):
            self.assertEqual(self.client.post(url, event, format="json", **headers).status_code,
                             200)
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        self.assertEqual(PaymentReceipt.objects.get().amount_cents, 10000)
        row.refresh_from_db()
        self.assertEqual(row.status, "confirmed")
        request.side_effect = None
        request.return_value = {"verification_status": "FAILURE"}
        self.assertEqual(self.client.post(url, event, format="json", **headers).status_code, 403)
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    @patch("apps.patients.paypal.PayPalClient.request")
    def test_reconciliation_never_captures_and_recovers_without_browser_return(self, request):
        request.side_effect = lambda *args, **kwargs: self.response
        self.start_checkout()
        self.response["status"] = "COMPLETED"
        output = StringIO()
        call_command("reconcile_paypal_sandbox", stdout=output)
        self.assertIn("verificados=1", output.getvalue())
        self.assertFalse(any(c.args[1].endswith("/capture") for c in request.call_args_list))
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    @patch("apps.patients.paypal.build_opener")
    def test_http_uses_sandbox_timeout_redaction_and_no_redirect_handler(self, opener):
        opener.return_value.open.side_effect = [
            BytesIO(json.dumps({"access_token": "synthetic-token"}).encode()),
            BytesIO(b'{"id":"SYNTHETICORDER1"}'),
        ]
        PayPalClient().request("GET", "/v2/checkout/orders/SYNTHETICORDER1")
        for call in opener.return_value.open.call_args_list:
            self.assertTrue(call.args[0].full_url.startswith("https://api-m.sandbox.paypal.com/"))
            self.assertEqual(call.kwargs["timeout"], 12)
        opener.return_value.open.side_effect = URLError("synthetic-secret synthetic-token")
        with self.assertRaises(PayPalUnavailable) as caught:
            PayPalClient().request("GET", "/v2/checkout/orders/SYNTHETICORDER1")
        self.assertNotIn("synthetic-secret", str(caught.exception))
        self.assertNotIn("synthetic-token", str(caught.exception))

    @patch("apps.patients.paypal.PayPalClient.request")
    def test_timeout_retry_reuses_create_key_and_unrelated_users_cannot_verify(self, request):
        row = Consultation.objects.get(pk=self.reserve().data["id"])
        url = f"{self.url}{row.pk}/checkout/"
        request.side_effect = PayPalUnavailable()
        self.assertEqual(self.client.post(url, {}).status_code, 503)
        first_key = request.call_args.kwargs["request_id"]
        request.side_effect = None
        request.return_value = self.order(row)
        self.assertEqual(self.client.post(url, {}).status_code, 200)
        self.assertEqual(first_key, request.call_args.kwargs["request_id"])
        other = get_user_model().objects.create_user(username="other-paypal-patient", is_staff=True)
        self.client.force_authenticate(other)
        request.reset_mock()
        self.assertEqual(self.client.post(f"{self.url}{row.pk}/verify-payment/", {}).status_code,
                         404)
        request.assert_not_called()
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(f"{self.url}{row.pk}/verify-payment/", {}).status_code,
                         403)

    @patch("apps.patients.paypal.PayPalClient.request")
    def test_capture_amount_mismatch_creates_review_not_confirmation(self, request):
        request.side_effect = lambda *args, **kwargs: self.response
        row = self.start_checkout()
        self.response["status"] = "COMPLETED"
        self.response["purchase_units"][0]["payments"]["captures"][0]["amount"]["value"] = "1.00"
        response = self.client.post(f"{self.url}{row.pk}/verify-payment/", {})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["needs_review"])
        self.assertEqual(PaymentReceipt.objects.get().result, "review")
