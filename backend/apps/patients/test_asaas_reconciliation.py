from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from . import test_asaas_payments, test_bookings, test_management_consultations
from .asaas import AsaasUnavailable
from .asaas_payments import record_check, verify_payment
from .models import AsaasSandboxPayment, Consultation, PaymentReceipt


@override_settings(DEBUG=True, ASAAS_SANDBOX_ENABLED=True,
                   ASAAS_SANDBOX_API_KEY="$aact_hmlg_synthetic-key",
                   ASAAS_SANDBOX_CUSTOMER_ID="cus_synthetic",
                   ASAAS_SANDBOX_WEBHOOK_TOKEN="synthetic-webhook-token-0123456789-abcd")
@patch('apps.patients.asaas_payments.AsaasSandboxClient')
class AsaasReconciliationTests(APITestCase):
    setUp = test_asaas_payments.AsaasPaymentTests.setUp
    reserve = test_bookings.BookingTests.reserve
    payment = test_asaas_payments.AsaasPaymentTests.payment
    start_checkout = test_asaas_payments.AsaasPaymentTests.start_checkout

    def test_pending_is_tracked_without_becoming_financial_review(self, mock):
        row, client, _ = self.start_checkout(mock)
        output = StringIO()
        call_command('reconcile_asaas_sandbox', stdout=output)
        order = AsaasSandboxPayment.objects.get()
        self.assertEqual(order.check_attempts, 1)
        self.assertEqual(order.last_check_result, 'pending')
        self.assertEqual(order.last_check_source, 'reconciliation')
        self.assertIsNotNone(order.last_checked_at)
        self.assertIn('aguardando=1', output.getvalue())
        self.assertIn('falhas=0', output.getvalue())
        row.refresh_from_db()
        self.assertFalse(row.needs_review)
        self.assertFalse(PaymentReceipt.objects.exists())
        client.create_pix_payment.assert_called_once()

    def test_manual_and_webhook_share_safe_tracking(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        verify_payment(row)
        order = AsaasSandboxPayment.objects.get()
        self.assertEqual((order.last_check_result, order.last_check_source), ('received', 'manual'))
        for _ in range(2):
            response = self.client.post('/api/v1/payments/asaas/sandbox/webhook/', {
                'id': 'evt_tracking', 'event': 'PAYMENT_RECEIVED',
                'payment': {'id': order.payment_id},
            }, format='json', HTTP_ASAAS_ACCESS_TOKEN='synthetic-webhook-token-0123456789-abcd')
            self.assertEqual(response.status_code, 200)
        order.refresh_from_db()
        self.assertEqual((order.check_attempts, order.last_check_source), (2, 'webhook'))
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    def test_failure_is_retried_independently_of_advanced_scan_cursor(self, mock):
        row, client, _ = self.start_checkout(mock)
        first = AsaasSandboxPayment.objects.get()
        later_row = Consultation.objects.create(
            direct_patient=self.patient, direct_professional=self.professional,
            starts_at=row.starts_at + timedelta(days=1), ends_at=row.ends_at + timedelta(days=1),
            blocked_until=row.blocked_until + timedelta(days=1), expires_at=row.expires_at,
            policy_version=row.policy_version,
        )
        later = AsaasSandboxPayment.objects.create(
            consultation=later_row, payment_id='pay_synthetic2', customer_id='cus_synthetic',
            due_date=first.due_date,
        )
        client.get_payment.side_effect = [AsaasUnavailable(), self.payment(
            later_row, id=later.payment_id,
        )]
        output = StringIO()
        with self.assertRaises(CommandError):
            call_command('reconcile_asaas_sandbox', stdout=output)
        first.refresh_from_db()
        later.refresh_from_db()
        self.assertEqual(first.last_check_result, 'unavailable')
        self.assertEqual(later.last_check_result, 'pending')
        self.assertIn(f'after_id={later.pk}', output.getvalue())
        client.get_payment.side_effect = None
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        client.create_pix_payment.reset_mock()
        call_command('reconcile_asaas_sandbox', retry_failures=True, stdout=StringIO())
        first.refresh_from_db()
        later.refresh_from_db()
        self.assertEqual(first.last_check_result, 'received')
        self.assertEqual((first.check_attempts, later.check_attempts), (2, 1))
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        client.create_pix_payment.assert_not_called()

    def test_divergence_uncertain_and_outage_are_distinct_and_sanitized(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, value=1)
        with self.assertRaises(CommandError):
            call_command('reconcile_asaas_sandbox', stdout=StringIO())
        order = AsaasSandboxPayment.objects.get()
        self.assertEqual(order.last_check_result, 'divergent')
        AsaasSandboxPayment.objects.filter(pk=order.pk).update(payment_id=None)
        with self.assertRaises(CommandError):
            call_command('reconcile_asaas_sandbox', stdout=StringIO())
        order.refresh_from_db()
        self.assertEqual(order.last_check_result, 'uncertain')
        self.assertEqual(order.check_attempts, 2)
        self.assertFalse(PaymentReceipt.objects.exists())

    def test_expired_received_and_refunded_are_counted_as_review_not_new_payment(self, mock):
        row, client, _ = self.start_checkout(mock)
        Consultation.objects.filter(pk=row.pk).update(expires_at=timezone.now()-timedelta(seconds=1))
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        output = StringIO()
        call_command('reconcile_asaas_sandbox', stdout=output)
        self.assertIn('em_analise=1', output.getvalue())
        self.assertEqual(AsaasSandboxPayment.objects.get().last_check_result, 'review')
        client.get_payment.return_value = self.payment(row, status='REFUNDED')
        output = StringIO()
        call_command('reconcile_asaas_sandbox', stdout=output)
        self.assertIn('estornados=1', output.getvalue())
        self.assertEqual(AsaasSandboxPayment.objects.get().last_check_result, 'refunded')
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    def test_disabled_command_never_checks_or_records(self, mock):
        self.start_checkout(mock)
        mock.reset_mock()
        with override_settings(ASAAS_SANDBOX_ENABLED=False), self.assertRaises(CommandError):
            call_command('reconcile_asaas_sandbox', stdout=StringIO())
        self.assertEqual(AsaasSandboxPayment.objects.get().check_attempts, 0)
        mock.assert_not_called()

    def test_old_attempt_cannot_replace_newer_result_or_financial_state(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        verify_payment(row)
        order = AsaasSandboxPayment.objects.get()
        old_attempt = order.check_attempts
        verify_payment(row)
        record_check(order.pk, old_attempt, 'unavailable', 'reconciliation')
        order.refresh_from_db()
        self.assertEqual(order.check_attempts, 2)
        self.assertEqual(order.last_check_result, 'received')
        self.assertEqual(order.last_check_source, 'manual')
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    def test_manual_pending_is_not_recorded_as_divergence(self, mock):
        row, _, _ = self.start_checkout(mock)
        response = self.client.post(f'{self.url}{row.pk}/asaas-verify-payment/', {})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(AsaasSandboxPayment.objects.get().last_check_result, 'pending')

    def test_retry_mode_finds_uncertain_creation_without_previous_check(self, mock):
        row = Consultation.objects.get(pk=self.reserve().data['id'])
        order = AsaasSandboxPayment.objects.create(
            consultation=row, customer_id='cus_synthetic', due_date=timezone.localdate(),
        )
        client = mock.return_value
        client.find_payments.return_value = {
            'data': [self.payment(row)], 'totalCount': 1, 'hasMore': False,
        }
        client.get_payment.return_value = self.payment(row)
        call_command('reconcile_asaas_sandbox', retry_failures=True, stdout=StringIO())
        order.refresh_from_db()
        self.assertEqual((order.payment_id, order.last_check_result), ('pay_synthetic1', 'pending'))
        client.create_pix_payment.assert_not_called()

    def test_failure_output_contains_no_provider_exception_or_identifiers(self, mock):
        _, client, _ = self.start_checkout(mock)
        client.get_payment.side_effect = AsaasUnavailable('private-provider-payload')
        output = StringIO()
        with self.assertRaises(CommandError) as error:
            call_command('reconcile_asaas_sandbox', stdout=output)
        for private in ('private-provider-payload', 'pay_synthetic1', 'cus_synthetic'):
            self.assertNotIn(private, output.getvalue() + str(error.exception))
        self.assertEqual(AsaasSandboxPayment.objects.get().last_check_result, 'unavailable')

    def test_pending_observation_does_not_claim_new_receipt_or_erase_old_one(self, mock):
        row, client, _ = self.start_checkout(mock)
        client.get_payment.return_value = self.payment(row, status='RECEIVED')
        verify_payment(row)
        client.get_payment.return_value = self.payment(row)
        output = StringIO()
        call_command('reconcile_asaas_sandbox', stdout=output)
        order = AsaasSandboxPayment.objects.get()
        self.assertEqual(order.last_check_result, 'pending')
        self.assertEqual(order.financial_status, 'received')
        self.assertIn('aguardando=1 recebidos=0', output.getvalue())
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        row.refresh_from_db()
        self.assertEqual(row.status, 'confirmed')


class PixQueueTests(APITestCase):
    setUp = test_management_consultations.ManagementConsultationTests.setUp
    authorize = test_management_consultations.ManagementConsultationTests.authorize
    row = test_management_consultations.ManagementConsultationTests.row
    url = test_management_consultations.ManagementConsultationTests.url

    def order(self, row, **changes):
        return AsaasSandboxPayment.objects.create(
            consultation=row, customer_id='cus_private', due_date=timezone.localdate(), **changes,
        )

    def test_uncertain_creation_is_visible_but_pending_and_rejected_are_not(self):
        self.authorize()
        uncertain = self.row(needs_review=False)
        self.order(uncertain)
        self.order(self.row(needs_review=False), payment_id='pay_pending')
        self.order(self.row(needs_review=False), creation_rejected=True)
        response = self.client.get(self.url)
        self.assertEqual(response.data['count'], 1)
        data = response.data['results'][0]
        self.assertEqual(data['id'], uncertain.pk)
        self.assertEqual(data['category'], 'payment_review')
        self.assertEqual(data['asaas_pending_reason'], 'uncertain')
        self.assertIsNone(data['asaas_last_checked_at'])
        self.assertEqual(data['asaas_check_attempts'], 0)

    def test_failure_metadata_is_restricted_and_does_not_leak_provider_data(self):
        row = self.row(needs_review=False)
        order = self.order(row, payment_id='pay_private', last_check_result='unavailable',
                           last_checked_at=timezone.now(), check_attempts=2,
                           last_check_source='reconciliation')
        for user in (None, self.user, self.professional.user, self.operator):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(f'{self.url}{row.pk}/').status_code, 403)
        self.authorize()
        data = self.client.get(f'{self.url}{row.pk}/').data
        self.assertEqual(data['asaas_pending_reason'], 'unavailable')
        self.assertEqual(data['asaas_check_attempts'], 2)
        self.assertEqual(data['asaas_last_check_source'], 'reconciliation')
        for private in ('cus_private', 'pay_private', self.patient.full_name, self.patient.phone):
            self.assertNotIn(private, str(data))
        order.last_check_result = 'pending'
        order.save(update_fields=['last_check_result'])
        self.assertEqual(self.client.get(f'{self.url}{row.pk}/').status_code, 404)
        row.refresh_from_db()
        self.assertFalse(row.needs_review)
