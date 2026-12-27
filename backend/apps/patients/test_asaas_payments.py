from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import StringIO
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import close_old_connections, connections
from django.test import TransactionTestCase, override_settings, skipUnlessDBFeature
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from . import test_bookings
from .asaas import AsaasUnavailable
from .models import (
    AsaasSandboxCustomer,
    AsaasSandboxEvent,
    AsaasSandboxPayment,
    Consultation,
    PaymentReceipt,
    PayPalSandboxOrder,
)


@override_settings(DEBUG=True, ASAAS_SANDBOX_ENABLED=True,
                   ASAAS_SANDBOX_API_KEY="$aact_hmlg_synthetic-key",
                   ASAAS_SANDBOX_CUSTOMER_ID="cus_synthetic")
@patch("apps.patients.asaas_payments.AsaasSandboxClient")
class AsaasPaymentTests(APITestCase):
    def setUp(self):
        test_bookings.BookingTests.setUp(self)
        AsaasSandboxCustomer.objects.create(patient=self.patient, customer_id='cus_synthetic',
                                           status='ready')
    reserve = test_bookings.BookingTests.reserve

    def payment(self, row, **extra):
        return {"id": "pay_synthetic1", "customer": "cus_synthetic", "value": 100,
                "externalReference": str(row.checkout_reference), "billingType": "PIX",
                "dueDate": timezone.localdate().isoformat(), "status": "PENDING",
                "deleted": False, "refunds": [], **extra}

    def start_checkout(self, mock_client):
        row = Consultation.objects.get(pk=self.reserve().data["id"])
        client = mock_client.return_value
        client.create_pix_payment.return_value = self.payment(row)
        client.get_payment.return_value = self.payment(row)
        client.get_pix_qr_code.return_value = {"payload": "SYNTHETIC-PIX-NOT-PAYABLE"}
        client.find_payments.return_value = {"data": [], "totalCount": 0, "hasMore": False}
        response = self.client.post(f"{self.url}{row.pk}/asaas-checkout/", {}, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        return row, client, response

    def test_checkout_creates_one_charge_and_never_confirms_by_qr(self, mock_client):
        self.link.delete()
        row, client, response = self.start_checkout(mock_client)
        self.assertEqual(response.data["payload"], "SYNTHETIC-PIX-NOT-PAYABLE")
        self.assertEqual(response.data["environment"], "sandbox")
        self.assertEqual(response.data["expires_at"], row.expires_at.isoformat())
        row.refresh_from_db()
        self.assertEqual(row.status, "reserved")
        self.assertFalse(PaymentReceipt.objects.exists())
        self.assertEqual(self.client.post(f"{self.url}{row.pk}/asaas-checkout/", {}).status_code,
                         200)
        self.assertEqual(client.create_pix_payment.call_count, 1)
        self.assertEqual(AsaasSandboxPayment.objects.get().payment_id, "pay_synthetic1")
        data = self.client.get(f"{self.url}{row.pk}/").data
        self.assertEqual(data["checkout_provider"], "asaas-sandbox")
        self.assertTrue(data["asaas_checkout_started"])
        # Nenhum dado de paciente ou material clínico pode sair para o provedor.
        self.assertEqual(set(client.create_pix_payment.call_args.kwargs),
                         {"customer_id", "reference", "amount_cents", "due_date"})
        self.assertEqual(client.create_pix_payment.call_args.kwargs["amount_cents"], 10000)

    def test_received_server_side_confirms_once_and_professional_sees_consultation(self, client):
        row, transport, _ = self.start_checkout(client)
        transport.get_payment.return_value = self.payment(row, status="RECEIVED")
        url = f"{self.url}{row.pk}/asaas-verify-payment/"
        for _ in range(2):
            response = self.client.post(url, {})
            self.assertEqual(response.status_code, 200, response.data)
            self.assertEqual(response.data["status"], "confirmed")
        receipt = PaymentReceipt.objects.get()
        self.assertEqual(receipt.provider, "asaas-sandbox")
        self.assertEqual(receipt.amount_cents, 10000)
        self.assertEqual(receipt.paid_at, AsaasSandboxPayment.objects.get().first_received_at)
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.get(self.url).data["results"][0]["id"], row.pk)

    def test_pending_confirmed_or_refunded_is_not_received_pix(self, client):
        row, transport, _ = self.start_checkout(client)
        for data in ({"status": "PENDING"}, {"status": "CONFIRMED"}):
            with self.subTest(data=data):
                transport.get_payment.return_value = self.payment(row, **data)
                self.assertEqual(self.client.post(f"{self.url}{row.pk}/asaas-verify-payment/", {})
                                 .status_code, 409)
        self.assertFalse(PaymentReceipt.objects.exists())

    def test_invalid_payment_fields_cannot_confirm(self, client):
        row, transport, _ = self.start_checkout(client)
        for field, value in (("id", "pay_other"), ("customer", "cus_other"),
                             ("externalReference", "other"), ("value", 1), ("value", "NaN"),
                             ("value", True), ("billingType", "CREDIT_CARD"),
                             ("deleted", True), ("dueDate", "2000-01-01")):
            with self.subTest(field=field, value=value):
                transport.get_payment.return_value = self.payment(row, status="RECEIVED",
                                                                 **{field: value})
                self.assertEqual(self.client.post(f"{self.url}{row.pk}/asaas-verify-payment/", {})
                                 .status_code, 409)
        self.assertFalse(PaymentReceipt.objects.exists())

    def test_expired_charge_is_not_shown_but_late_received_payment_goes_to_review(self, client):
        row, transport, _ = self.start_checkout(client)
        Consultation.objects.filter(pk=row.pk).update(
            expires_at=timezone.now() - timedelta(seconds=1),
        )
        self.assertEqual(self.client.post(f"{self.url}{row.pk}/asaas-checkout/", {}).status_code,
                         409)
        transport.get_payment.return_value = self.payment(row, status="RECEIVED")
        response = self.client.post(f"{self.url}{row.pk}/asaas-verify-payment/", {})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data["needs_review"])
        self.assertEqual(response.data["status"], "cancelled")
        self.assertEqual(PaymentReceipt.objects.get().result, "review")

    def test_cancellation_during_network_never_displays_qr(self, client):
        row = Consultation.objects.get(pk=self.reserve().data["id"])
        def create(**kwargs):
            Consultation.objects.filter(pk=row.pk).update(status="cancelled")
            return self.payment(row)
        client.return_value.create_pix_payment.side_effect = create
        client.return_value.get_pix_qr_code.return_value = {"payload": "SYNTHETIC"}
        response = self.client.post(f"{self.url}{row.pk}/asaas-checkout/", {})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(AsaasSandboxPayment.objects.get().payment_id, "pay_synthetic1")
        self.assertFalse(PaymentReceipt.objects.exists())

    def test_timeout_never_reposts_and_recovers_only_a_single_matching_charge(self, mock_client):
        row = Consultation.objects.get(pk=self.reserve().data["id"])
        client = mock_client.return_value
        client.create_pix_payment.side_effect = AsaasUnavailable()
        url = f"{self.url}{row.pk}/asaas-checkout/"
        self.assertEqual(self.client.post(url, {}).status_code, 503)
        self.assertIsNone(AsaasSandboxPayment.objects.get().payment_id)
        client.find_payments.return_value = {"data": [], "totalCount": 0, "hasMore": False}
        self.assertEqual(self.client.post(url, {}).status_code, 409)
        client.find_payments.return_value = {"data": [self.payment(row)], "totalCount": 1,
                                             "hasMore": False}
        client.get_payment.return_value = self.payment(row)
        client.get_pix_qr_code.return_value = {"payload": "SYNTHETIC"}
        self.assertEqual(self.client.post(url, {}).status_code, 200)
        self.assertEqual(client.create_pix_payment.call_count, 1)

    def test_ambiguous_recovery_never_picks_first_or_creates_again(self, mock_client):
        row, client, _ = self.start_checkout(mock_client)
        AsaasSandboxPayment.objects.filter(consultation=row).update(payment_id=None)
        for result in ({"data": [self.payment(row)] * 2, "totalCount": 2, "hasMore": False},
                       {"data": [self.payment(row)], "totalCount": 1, "hasMore": True},
                       {"data": [{**self.payment(row), "customer": "cus_other"}],
                        "totalCount": 1, "hasMore": False}):
            client.find_payments.return_value = result
            self.assertEqual(self.client.post(f"{self.url}{row.pk}/asaas-checkout/", {})
                             .status_code, 409)
        self.assertEqual(client.create_pix_payment.call_count, 1)

    def test_asaas_and_paypal_are_mutually_exclusive_for_same_reservation(self, client):
        row, _, _ = self.start_checkout(client)
        with patch("apps.patients.paypal.PayPalClient.request") as request:
            with override_settings(PAYPAL_SANDBOX_CLIENT_ID="synthetic",
                                   PAYPAL_SANDBOX_CLIENT_SECRET="synthetic",
                                   PAYPAL_SANDBOX_MERCHANT_ID="synthetic",
                                   PAYPAL_SANDBOX_RETURN_ORIGIN="http://localhost:3000"):
                self.assertEqual(self.client.post(f"{self.url}{row.pk}/checkout/", {})
                                 .status_code, 409)
            request.assert_not_called()
        AsaasSandboxPayment.objects.get().delete()
        PayPalSandboxOrder.objects.create(consultation=row)
        self.assertEqual(self.client.post(f"{self.url}{row.pk}/asaas-checkout/", {}).status_code,
                         409)

    def test_other_accounts_staff_professionals_anonymous_and_csrf_cannot_pay(self, client):
        row, _, _ = self.start_checkout(client)
        other = get_user_model().objects.create_user(username="asaas-outsider", is_staff=True)
        for user in (other, self.professional.user, None):
            self.client.force_authenticate(user)
            for action in ("asaas-checkout", "asaas-verify-payment"):
                self.assertIn(self.client.post(f"{self.url}{row.pk}/{action}/", {}).status_code,
                              (403, 404))
        session = APIClient(enforce_csrf_checks=True)
        session.force_login(self.user)
        self.assertEqual(session.post(f"{self.url}{row.pk}/asaas-checkout/", {}).status_code, 403)

    def test_browser_cannot_supply_financial_or_provider_fields(self, client):
        row, _, _ = self.start_checkout(client)
        for action in ("asaas-checkout", "asaas-verify-payment"):
            for field in ("value", "status", "customer", "payment_id", "externalReference"):
                self.assertEqual(self.client.post(f"{self.url}{row.pk}/{action}/", {field: "x"})
                                 .status_code, 400)
            self.assertEqual(self.client.get(f"{self.url}{row.pk}/{action}/").status_code, 405)

    def test_config_missing_or_disabled_and_hosted_environment_never_calls_provider(self, client):
        row = Consultation.objects.get(pk=self.reserve().data["id"])
        for config in ({"ASAAS_SANDBOX_ENABLED": False},
                       {"DEBUG": False}, {"ASAAS_SANDBOX_API_KEY": "$aact_prod_synthetic"}):
            with self.subTest(config=list(config)), override_settings(**config):
                self.assertEqual(self.client.post(f"{self.url}{row.pk}/asaas-checkout/", {})
                                 .status_code, 503)
        client.assert_not_called()
        self.assertFalse(AsaasSandboxPayment.objects.exists())

    def test_qr_payload_is_bounded_and_provider_failure_does_not_create_another_charge(self, mock):
        row, client, _ = self.start_checkout(mock)
        for payload in ("", "x" * 8193, "invalid\ncode", None):
            client.get_pix_qr_code.return_value = {"payload": payload}
            self.assertEqual(self.client.post(f"{self.url}{row.pk}/asaas-checkout/", {})
                             .status_code, 503)
        self.assertEqual(client.create_pix_payment.call_count, 1)

    def test_existing_order_retains_original_customer_after_config_change(self, mock):
        row, client, _ = self.start_checkout(mock)
        with override_settings(ASAAS_SANDBOX_CUSTOMER_ID="cus_changed"):
            self.assertEqual(self.client.post(f"{self.url}{row.pk}/asaas-checkout/", {})
                             .status_code, 200)
        self.assertEqual(client.create_pix_payment.call_count, 1)
        self.assertEqual(AsaasSandboxPayment.objects.get().customer_id, "cus_synthetic")

    def test_new_charge_requires_individual_customer_never_uses_shared_config(self, mock):
        AsaasSandboxCustomer.objects.all().delete()
        row = Consultation.objects.get(pk=self.reserve().data['id'])
        response = self.client.post(f'{self.url}{row.pk}/asaas-checkout/', {})
        self.assertEqual(response.status_code, 409)
        self.assertIn('Meus dados', str(response.data))
        mock.assert_not_called()
        self.assertFalse(AsaasSandboxPayment.objects.exists())

    def test_legacy_charge_remains_verifiable_without_individual_link(self, mock):
        row, client, _ = self.start_checkout(mock)
        AsaasSandboxCustomer.objects.all().delete()
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        self.assertEqual(self.client.post(f'{self.url}{row.pk}/asaas-verify-payment/', {})
                         .status_code, 200)

    def test_individual_link_is_used_instead_of_shared_customer(self, mock):
        AsaasSandboxCustomer.objects.filter(patient=self.patient).update(customer_id='cus_own')
        row = Consultation.objects.get(pk=self.reserve().data['id'])
        client = mock.return_value
        client.create_pix_payment.return_value = self.payment(row, customer='cus_own')
        client.get_payment.return_value = self.payment(row, customer='cus_own')
        client.get_pix_qr_code.return_value = {'payload': 'SYNTHETIC'}
        self.assertEqual(self.client.post(f'{self.url}{row.pk}/asaas-checkout/', {}).status_code,
                         200)
        self.assertEqual(client.create_pix_payment.call_args.kwargs['customer_id'], 'cus_own')

    def test_list_advertises_pix_only_when_locally_configured(self, client):
        self.assertTrue(self.client.get(self.url).data["asaas_pix_available"])
        for config in ({"DEBUG": False}, {"ASAAS_SANDBOX_ENABLED": False}):
            with self.subTest(config=list(config)), override_settings(**config):
                self.assertFalse(self.client.get(self.url).data["asaas_pix_available"])
        client.assert_not_called()


@override_settings(DEBUG=True, ASAAS_SANDBOX_ENABLED=True,
                   ASAAS_SANDBOX_API_KEY="$aact_hmlg_synthetic-key",
                   ASAAS_SANDBOX_CUSTOMER_ID="cus_synthetic")
class AsaasConcurrencyTests(TransactionTestCase):
    client_class = APIClient
    setUp = AsaasPaymentTests.setUp
    reserve = test_bookings.BookingTests.reserve
    payment = AsaasPaymentTests.payment

    def parallel_actions(self, row, action):
        barrier = Barrier(2)
        def attempt(_):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(self.user)
                barrier.wait(timeout=10)
                return client.post(f"{self.url}{row.pk}/{action}/", {}).status_code
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:
            return list(pool.map(attempt, range(2)))

    @skipUnlessDBFeature("has_select_for_update")
    @patch("apps.patients.asaas_payments.AsaasSandboxClient")
    def test_two_checkout_requests_send_only_one_post(self, mock):
        row = Consultation.objects.get(pk=self.reserve().data["id"])
        client = mock.return_value
        client.create_pix_payment.return_value = self.payment(row)
        client.get_payment.return_value = self.payment(row)
        client.get_pix_qr_code.return_value = {"payload": "SYNTHETIC"}
        client.find_payments.return_value = {"data": [], "totalCount": 0, "hasMore": False}
        statuses = self.parallel_actions(row, "asaas-checkout")
        self.assertTrue(all(status in (200, 409) for status in statuses), statuses)
        self.assertIn(200, statuses)
        self.assertEqual(client.create_pix_payment.call_count, 1)
        self.assertEqual(AsaasSandboxPayment.objects.count(), 1)

    @skipUnlessDBFeature("has_select_for_update")
    @patch("apps.patients.asaas_payments.AsaasSandboxClient")
    def test_two_verifications_create_one_receipt_and_one_payment_event(self, mock):
        row = Consultation.objects.get(pk=self.reserve().data["id"])
        AsaasSandboxPayment.objects.create(consultation=row, customer_id="cus_synthetic",
                                           due_date=timezone.localdate(),
                                           payment_id="pay_synthetic1")
        mock.return_value.get_payment.return_value = self.payment(row, status="RECEIVED")
        self.assertEqual(self.parallel_actions(row, "asaas-verify-payment"), [200, 200])
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        self.assertEqual(row.events.filter(kind="payment_confirmed").count(), 1)

    @skipUnlessDBFeature("has_select_for_update")
    @override_settings(ASAAS_SANDBOX_WEBHOOK_TOKEN="synthetic-webhook-token-0123456789-abcd")
    @patch("apps.patients.asaas_payments.AsaasSandboxClient")
    def test_parallel_webhook_delivery_preserves_one_receipt_and_event(self, mock):
        row = Consultation.objects.get(pk=self.reserve().data["id"])
        AsaasSandboxPayment.objects.create(
            consultation=row, customer_id="cus_synthetic", due_date=timezone.localdate(),
            payment_id="pay_synthetic1",
        )
        mock.return_value.get_payment.return_value = self.payment(row, status="RECEIVED")
        barrier = Barrier(2)
        def notify(_):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return APIClient().post('/api/v1/payments/asaas/sandbox/webhook/', {
                    'id': 'evt_synthetic1', 'event': 'PAYMENT_RECEIVED',
                    'payment': {'id': 'pay_synthetic1'},
                }, format='json', HTTP_ASAAS_ACCESS_TOKEN='synthetic-webhook-token-0123456789-abcd'
                ).status_code
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(notify, range(2))), [200, 200])
        self.assertEqual(AsaasSandboxEvent.objects.count(), 1)
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        self.assertEqual(row.events.filter(kind="payment_confirmed").count(), 1)

    @skipUnlessDBFeature("has_select_for_update")
    @override_settings(ASAAS_SANDBOX_WEBHOOK_TOKEN="synthetic-webhook-token-0123456789-abcd")
    @patch("apps.patients.asaas_payments.AsaasSandboxClient")
    def test_webhook_manual_and_reconciliation_share_one_receipt_and_track_attempts(self, mock):
        row = Consultation.objects.get(pk=self.reserve().data['id'])
        order = AsaasSandboxPayment.objects.create(
            consultation=row, customer_id='cus_synthetic', due_date=timezone.localdate(),
            payment_id='pay_synthetic1',
        )
        mock.return_value.get_payment.return_value = self.payment(row, status='RECEIVED')
        barrier = Barrier(3)

        def check(kind):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                client = APIClient()
                if kind == 'webhook':
                    return client.post('/api/v1/payments/asaas/sandbox/webhook/', {
                        'id': 'evt_three_sources', 'event': 'PAYMENT_RECEIVED',
                        'payment': {'id': 'pay_synthetic1'},
                    }, format='json',
                        HTTP_ASAAS_ACCESS_TOKEN='synthetic-webhook-token-0123456789-abcd',
                    ).status_code
                if kind == 'manual':
                    client.force_authenticate(self.user)
                    return client.post(f'{self.url}{row.pk}/asaas-verify-payment/', {}).status_code
                call_command('reconcile_asaas_sandbox', stdout=StringIO())
                return 200
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=3) as pool:
            self.assertEqual(list(pool.map(check, ('webhook', 'manual', 'reconciliation'))),
                             [200, 200, 200])
        order.refresh_from_db()
        self.assertEqual(order.check_attempts, 3)
        self.assertEqual(order.last_check_result, 'received')
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        self.assertEqual(AsaasSandboxEvent.objects.count(), 1)
        self.assertEqual(row.events.filter(kind='payment_confirmed').count(), 1)
        mock.return_value.create_pix_payment.assert_not_called()


@override_settings(
    DEBUG=False, NETNEURO_HOMOLOGATION=True, BOOKINGS_ENABLED=True,
    CLINICAL_DRAFTS_ENABLED=False, SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True,
    SECURE_SSL_REDIRECT=True, SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"),
    CSRF_TRUSTED_ORIGINS=["https://synthetic-web.example.invalid"],
    ASAAS_SANDBOX_ENABLED=True, ASAAS_SANDBOX_API_KEY="$aact_hmlg_synthetic-key",
    ASAAS_SANDBOX_CUSTOMER_ID="cus_synthetic",
)
@patch("apps.patients.asaas_payments.AsaasSandboxClient")
class AsaasHostedPaymentTests(APITestCase):
    reserve = test_bookings.BookingTests.reserve
    payment = AsaasPaymentTests.payment
    start_checkout = AsaasPaymentTests.start_checkout

    def setUp(self):
        AsaasPaymentTests.setUp(self)
        self.client.defaults['HTTP_X_FORWARDED_PROTO'] = 'https'

    def test_hosted_checkout_and_verification_are_idempotent_without_debug(self, mock):
        self.assertTrue(self.client.get(self.url).data['asaas_pix_available'])
        row, client, response = self.start_checkout(mock)
        self.assertEqual(response.data['environment'], 'sandbox')
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        for _ in range(2):
            result = self.client.post(f'{self.url}{row.pk}/asaas-verify-payment/', {})
            self.assertEqual(result.status_code, 200, result.data)
            self.assertEqual(result.data['status'], 'confirmed')
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        self.assertEqual(client.create_pix_payment.call_count, 1)

    def test_hosted_csrf_and_owner_checks_precede_provider_calls(self, mock):
        row = Consultation.objects.get(pk=self.reserve().data['id'])
        headers = {'HTTP_X_FORWARDED_PROTO': 'https',
                   'HTTP_ORIGIN': 'https://synthetic-web.example.invalid'}
        session = APIClient(enforce_csrf_checks=True)
        session.force_login(self.user)
        token = session.get('/api/v1/auth/csrf/', **headers).data['csrfToken']
        for action in ('asaas-checkout', 'asaas-verify-payment'):
            url = f'{self.url}{row.pk}/{action}/'
            self.assertEqual(session.post(url, {}, **headers).status_code, 403)
            self.assertEqual(session.post(url, {}, HTTP_X_CSRFTOKEN=token,
                                          HTTP_X_FORWARDED_PROTO='https',
                                          HTTP_ORIGIN='https://outsider.example.invalid')
                             .status_code, 403)
        other = get_user_model().objects.create_user(username='hosted-asaas-outsider')
        self.client.force_authenticate(other)
        self.assertEqual(self.client.post(f'{self.url}{row.pk}/asaas-checkout/', {}).status_code,
                         404)
        mock.assert_not_called()

    def test_valid_hosted_session_and_csrf_can_prepare_pix(self, mock):
        row = Consultation.objects.get(pk=self.reserve().data['id'])
        client = mock.return_value
        client.create_pix_payment.return_value = self.payment(row)
        client.get_payment.return_value = self.payment(row)
        client.get_pix_qr_code.return_value = {'payload': 'SYNTHETIC-PIX-NOT-PAYABLE'}
        session = APIClient(enforce_csrf_checks=True)
        session.force_login(self.user)
        headers = {'HTTP_X_FORWARDED_PROTO': 'https',
                   'HTTP_ORIGIN': 'https://synthetic-web.example.invalid'}
        token = session.get('/api/v1/auth/csrf/', **headers).data['csrfToken']
        result = session.post(f'{self.url}{row.pk}/asaas-checkout/', {},
                              HTTP_X_CSRFTOKEN=token, **headers)
        self.assertEqual(result.status_code, 200, result.data)
        self.assertEqual(result.data['environment'], 'sandbox')

    def test_disabling_hosted_sandbox_hides_pix_and_blocks_network(self, mock):
        row = Consultation.objects.get(pk=self.reserve().data['id'])
        with override_settings(ASAAS_SANDBOX_ENABLED=False):
            self.assertFalse(self.client.get(self.url).data['asaas_pix_available'])
            for action in ('asaas-checkout', 'asaas-verify-payment'):
                self.assertEqual(self.client.post(f'{self.url}{row.pk}/{action}/', {}).status_code,
                                 503)
        mock.assert_not_called()
