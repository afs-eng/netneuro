from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APITestCase

from . import test_asaas_payments, test_bookings
from .asaas import AsaasUnavailable
from .models import AsaasSandboxEvent, AsaasSandboxPayment, Consultation, PaymentReceipt


@override_settings(DEBUG=True, ASAAS_SANDBOX_ENABLED=True,
                   ASAAS_SANDBOX_API_KEY="$aact_hmlg_synthetic-key",
                   ASAAS_SANDBOX_CUSTOMER_ID="cus_synthetic",
                   ASAAS_SANDBOX_WEBHOOK_TOKEN="synthetic-webhook-token-0123456789-abcd")
@patch('apps.patients.asaas_payments.AsaasSandboxClient')
class AsaasUpdateTests(APITestCase):
    setUp = test_asaas_payments.AsaasPaymentTests.setUp
    reserve = test_bookings.BookingTests.reserve
    payment = test_asaas_payments.AsaasPaymentTests.payment
    start_checkout = test_asaas_payments.AsaasPaymentTests.start_checkout
    webhook = '/api/v1/payments/asaas/sandbox/webhook/'

    def notify(self, row, event_id='evt_synthetic1', event='PAYMENT_RECEIVED', **extra):
        return self.client.post(self.webhook, {
            'id': event_id, 'event': event,
            'payment': self.payment(row, status='RECEIVED', **extra),
        }, format='json', HTTP_ASAAS_ACCESS_TOKEN='synthetic-webhook-token-0123456789-abcd')

    def test_webhook_confirms_once_using_get_not_payload(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        for _ in range(2):
            self.assertEqual(self.notify(row).status_code, 200)
        row.refresh_from_db()
        self.assertEqual(row.status, 'confirmed')
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        self.assertEqual(row.events.filter(kind='payment_confirmed').count(), 1)

    def test_webhook_pending_get_does_not_confirm_even_with_received_event(self, mock):
        row, client, _ = self.start_checkout(mock)
        self.assertEqual(self.notify(row).status_code, 503)
        self.assertFalse(PaymentReceipt.objects.exists())
        self.assertFalse(AsaasSandboxEvent.objects.exists())
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        self.assertEqual(self.notify(row).status_code, 200)
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    def test_webhook_ampersand_event_id_is_preserved_and_deduplicated(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        client.get_payment.reset_mock()
        # ID opaco: inclui separador usado pelo provedor, sem dados externos reais.
        event_id = 'evt_synthetic_received&12345678'
        for _ in range(2):
            self.assertEqual(self.notify(row, event_id).status_code, 200)
        row.refresh_from_db()
        self.assertEqual(row.status, 'confirmed')
        self.assertEqual(AsaasSandboxEvent.objects.get().event_id, event_id)
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        self.assertEqual(row.events.filter(kind='payment_confirmed').count(), 1)
        client.get_payment.assert_called_once()

    def test_ampersand_event_retries_after_provider_failure(self, mock):
        row, client, _ = self.start_checkout(mock)
        event_id = 'evt_synthetic_retry&12345678'
        client.get_payment.side_effect = AsaasUnavailable()
        self.assertEqual(self.notify(row, event_id).status_code, 503)
        self.assertFalse(AsaasSandboxEvent.objects.exists())
        self.assertFalse(PaymentReceipt.objects.exists())
        client.get_payment.side_effect = None
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        self.assertEqual(self.notify(row, event_id).status_code, 200)
        self.assertEqual(self.notify(row, event_id).status_code, 200)
        self.assertEqual(AsaasSandboxEvent.objects.get().event_id, event_id)
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    def test_event_id_limit_and_payment_id_validation_remain_strict(self, mock):
        invalid_ids = ('', 'evt_' + 'a' * 125, 'evt_bad/part&1', 'evt_bad?x=1',
                       'evt_bad\n', 'evt_bad\x00', 'evt_bad space', 'evt_á&1', None, 123)
        payloads = [{'id': value, 'event': 'PAYMENT_RECEIVED',
                     'payment': {'id': 'pay_synthetic1'}} for value in invalid_ids]
        payloads.append({'id': 'evt_synthetic&123', 'event': 'PAYMENT_RECEIVED',
                         'payment': {'id': 'pay_synthetic&123'}})
        for payload in payloads:
            with self.subTest(payload=payload):
                response = self.client.post(
                    self.webhook, payload, format='json',
                    HTTP_ASAAS_ACCESS_TOKEN='synthetic-webhook-token-0123456789-abcd',
                )
                self.assertEqual(response.status_code, 400)
        mock.assert_not_called()
        self.assertFalse(AsaasSandboxEvent.objects.exists())

    def test_event_id_at_storage_limit_is_accepted(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        event_id = 'evt_' + 'a' * 122 + '&1'
        self.assertEqual(len(event_id), 128)
        self.assertEqual(self.notify(row, event_id).status_code, 200)
        self.assertEqual(AsaasSandboxEvent.objects.get().event_id, event_id)

    def test_ampersand_event_after_manual_verification_does_not_duplicate_receipt(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        response = self.client.post(f'{self.url}{row.pk}/asaas-verify-payment/', {})
        self.assertEqual(response.status_code, 200)
        receipt = PaymentReceipt.objects.get()
        for _ in range(2):
            self.assertEqual(self.notify(row, 'evt_synthetic_delayed&123').status_code, 200)
        self.assertEqual(PaymentReceipt.objects.get().pk, receipt.pk)
        self.assertEqual(row.events.filter(kind='payment_confirmed').count(), 1)
        self.assertEqual(AsaasSandboxEvent.objects.count(), 1)

    def test_invalid_webhook_auth_never_contacts_provider(self, mock):
        for token in ('', 'wrong', '$aact_hmlg_synthetic-key'):
            result = self.client.post(self.webhook, {}, format='json',
                                      HTTP_ASAAS_ACCESS_TOKEN=token)
            self.assertEqual(result.status_code, 403)
        mock.assert_not_called()

    def test_refund_after_confirmation_is_sticky_and_does_not_erase_receipt(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        self.assertEqual(self.notify(row).status_code, 200)
        receipt = PaymentReceipt.objects.get()
        client.get_payment.return_value = self.payment(row, status='REFUNDED')
        self.assertEqual(self.notify(row, 'evt_refund', 'PAYMENT_REFUNDED').status_code, 200)
        row.refresh_from_db()
        self.assertTrue(row.needs_review)
        self.assertEqual(row.status, 'confirmed')
        self.assertEqual(AsaasSandboxPayment.objects.get().financial_status, 'refunded')
        data = self.client.get(f'{self.url}{row.pk}/').data
        self.assertEqual(data['payment_status'], 'review')
        self.assertEqual(data['asaas_financial_status'], 'refunded')
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        self.assertEqual(self.notify(row, 'evt_older_received').status_code, 200)
        self.assertEqual(AsaasSandboxPayment.objects.get().financial_status, 'refunded')
        self.assertEqual(PaymentReceipt.objects.get().pk, receipt.pk)
        self.assertEqual(row.events.filter(kind='asaas_refunded').count(), 1)
        self.assertEqual(self.client.post(f'{self.url}{row.pk}/contact/', {}).status_code, 409)

    def test_refunded_before_confirmation_never_creates_paid_receipt(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='REFUNDED')
        self.assertEqual(self.notify(row, event='PAYMENT_REFUNDED').status_code, 200)
        self.assertFalse(PaymentReceipt.objects.exists())
        row.refresh_from_db()
        self.assertTrue(row.needs_review)

    def test_conciliation_command_never_creates_payments(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        client.create_pix_payment.reset_mock()
        output = StringIO()
        call_command('reconcile_asaas_sandbox', stdout=output)
        self.assertIn('verificados=1', output.getvalue())
        client.create_pix_payment.assert_not_called()
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    def test_400_rejection_can_retry_same_reservation_but_timeout_cannot(self, mock):
        from .asaas import AsaasRejected
        row = Consultation.objects.get(pk=self.reserve().data['id'])
        client = mock.return_value
        client.create_pix_payment.side_effect = AsaasRejected()
        url = f'{self.url}{row.pk}/asaas-checkout/'
        self.assertEqual(self.client.post(url, {}).status_code, 409)
        self.assertTrue(AsaasSandboxPayment.objects.get().creation_rejected)
        client.find_payments.return_value = {'data': [], 'totalCount': 0, 'hasMore': False}
        client.create_pix_payment.side_effect = None
        client.create_pix_payment.return_value = self.payment(row)
        client.get_payment.return_value = self.payment(row)
        client.get_pix_qr_code.return_value = {'payload': 'SYNTHETIC'}
        self.assertEqual(self.client.post(url, {}).status_code, 200)
        self.assertEqual(client.create_pix_payment.call_count, 2)

    def test_provider_outage_retries_same_event_without_duplicate_effects(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.side_effect = AsaasUnavailable()
        self.assertEqual(self.notify(row).status_code, 503)
        self.assertFalse(AsaasSandboxEvent.objects.exists())
        client.get_payment.side_effect = None
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        self.assertEqual(self.notify(row).status_code, 200)
        self.assertEqual(self.notify(row).status_code, 200)
        self.assertEqual(AsaasSandboxEvent.objects.count(), 1)
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    def test_partial_refund_and_pending_refund_hold_receipt_and_contact(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        self.assertEqual(self.notify(row).status_code, 200)
        for index, status in enumerate(('PENDING', 'DONE', 'CANCELLED')):
            client.get_payment.return_value = self.payment(
                row, status='RECEIVED', refunds=[{'status': status, 'value': 20}],
            )
            self.assertEqual(self.notify(row, f'evt_refund_{index}').status_code, 200)
            order = AsaasSandboxPayment.objects.get()
            self.assertEqual(order.financial_status, 'review')
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        self.assertEqual(row.events.filter(kind='asaas_review').count(), 1)

    def test_refund_event_waits_for_provider_sync_without_confirming(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        self.assertEqual(self.notify(row, event='PAYMENT_REFUNDED').status_code, 503)
        self.assertFalse(PaymentReceipt.objects.exists())
        client.get_payment.return_value = self.payment(row, status='REFUNDED')
        self.assertEqual(self.notify(row, event='PAYMENT_REFUNDED').status_code, 200)

    def test_invalid_fields_and_disabled_webhook_never_contact_provider(self, mock):
        for payload in ([], {}, {'id': '../evt', 'event': 'PAYMENT_RECEIVED',
                                 'payment': {'id': 'pay_synthetic1'}}):
            response = self.client.post(
                self.webhook, payload, format='json',
                HTTP_ASAAS_ACCESS_TOKEN='synthetic-webhook-token-0123456789-abcd',
            )
            self.assertEqual(response.status_code, 400)
        with override_settings(ASAAS_SANDBOX_WEBHOOK_TOKEN=''):
            self.assertEqual(self.client.post(self.webhook, {}, format='json').status_code, 503)
        mock.assert_not_called()

    def test_mismatch_never_acknowledges_or_creates_receipt(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED', value=1)
        self.assertEqual(self.notify(row).status_code, 409)
        self.assertFalse(AsaasSandboxEvent.objects.exists())
        self.assertFalse(PaymentReceipt.objects.exists())

    def test_timeout_stays_uncertain_and_never_reposts(self, mock):
        row = Consultation.objects.get(pk=self.reserve().data['id'])
        client = mock.return_value
        client.create_pix_payment.side_effect = AsaasUnavailable()
        url = f'{self.url}{row.pk}/asaas-checkout/'
        self.assertEqual(self.client.post(url, {}).status_code, 503)
        self.assertFalse(AsaasSandboxPayment.objects.get().creation_rejected)
        client.find_payments.return_value = {'data': [], 'totalCount': 0, 'hasMore': False}
        self.assertEqual(self.client.post(url, {}).status_code, 409)
        self.assertEqual(client.create_pix_payment.call_count, 1)
