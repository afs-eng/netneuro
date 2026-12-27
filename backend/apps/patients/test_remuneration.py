from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import IntegrityError, close_old_connections, connections, transaction
from django.test import TransactionTestCase, skipUnlessDBFeature
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient, APITestCase

from . import models, test_bookings
from .payout_calendar import BRASILIA
from .test_care import professional


class RemunerationTests(APITestCase):
    reserve = test_bookings.BookingTests.reserve
    paid = test_bookings.BookingTests.paid

    def setUp(self):
        self.clock = patch('django.utils.timezone.now',
                           return_value=datetime(2027, 1, 17, 12, tzinfo=BRASILIA))
        self.now = self.clock.start()
        self.addCleanup(self.clock.stop)
        test_bookings.BookingTests.setUp(self)

    def finish(self, row, ended_at='2027-01-20T17:00:00-03:00', **extra):
        self.now.return_value = datetime(2027, 1, 20, 18, tzinfo=BRASILIA)
        self.client.force_authenticate(self.professional.user)
        return self.client.post(f'{self.url}{row.pk}/outcome/', {
            'revision': row.revision, 'outcome': 'completed',
            'actual_ended_at': ended_at, **extra,
        }, format='json')

    def test_completion_and_single_pending_accrual_preserve_authorship_and_amount(self):
        row = self.paid()
        row.professional_cents = 3700
        row.save()
        response = self.finish(row)
        self.assertEqual(response.status_code, 200, response.data)
        completion = models.ConsultationCompletion.objects.get()
        self.assertEqual(completion.recorded_by, self.professional.user)
        self.assertEqual(completion.ended_at, datetime(2027, 1, 20, 17, tzinfo=BRASILIA))
        self.assertEqual(completion.recorded_at, self.now.return_value)
        self.assertEqual(response.data['completion']['ended_at'], '2027-01-20T17:00:00-03:00')
        entry = models.RemunerationEntry.objects.get()
        self.assertEqual(entry.amount_cents, 3700)
        self.assertEqual(entry.currency, 'BRL')
        self.assertEqual(entry.status, 'pending')
        self.assertEqual(entry.review_reason, '')
        self.assertEqual(entry.period.ends_at, completion.ended_at)
        self.assertEqual(self.finish(row).status_code, 409)
        self.assertEqual(models.RemunerationEntry.objects.count(), 1)
        self.assertEqual(row.events.filter(kind='completed').count(), 1)

    def test_after_cutoff_uses_next_period_not_registration_date(self):
        row = self.paid()
        self.assertEqual(self.finish(row, '2027-01-20T17:00:01-03:00').status_code, 200)
        entry = models.RemunerationEntry.objects.get()
        self.assertEqual(entry.period.ends_at, datetime(2027, 2, 20, 17, tzinfo=BRASILIA))

    def test_missing_naive_future_and_before_start_endings_are_rejected(self):
        row = self.paid()
        for value in (None, '', 'invalid', '2027-01-20T17:00:00',
                      '2027-01-20T19:00:00-03:00', row.starts_at.isoformat(),
                      (row.starts_at - timedelta(seconds=1)).isoformat()):
            with self.subTest(value=value):
                response = self.finish(row, value)
                self.assertEqual(response.status_code, 400)
                row.refresh_from_db()
                self.assertEqual(row.status, 'confirmed')
        self.assertFalse(models.ConsultationCompletion.objects.exists())
        self.assertFalse(models.RemunerationEntry.objects.exists())

    def test_completed_requires_declaration_and_absence_does_not_accept_it(self):
        row = self.paid()
        self.client.force_authenticate(self.professional.user)
        self.now.return_value = row.ends_at + timedelta(seconds=1)
        url = f'{self.url}{row.pk}/outcome/'
        self.assertEqual(self.client.post(url, {
            'revision': row.revision, 'outcome': 'completed',
        }, format='json').status_code, 400)
        self.assertEqual(self.client.post(url, {
            'revision': row.revision, 'outcome': 'patient_absent',
            'actual_ended_at': row.ends_at.isoformat(),
        }, format='json').status_code, 400)
        self.assertEqual(self.client.post(url, {
            'revision': row.revision, 'outcome': 'patient_absent',
        }, format='json').status_code, 200)
        self.assertFalse(models.ConsultationCompletion.objects.exists())
        self.assertFalse(models.RemunerationEntry.objects.exists())

    def test_other_users_patient_staff_and_suspended_professional_cannot_declare(self):
        row = self.paid()
        self.now.return_value = row.ends_at + timedelta(seconds=1)
        payload = {'revision': row.revision, 'outcome': 'completed',
                   'actual_ended_at': row.ends_at.isoformat()}
        outsider = professional('remuneration-outsider').user
        staff = get_user_model().objects.create_user(username='financial-staff', is_staff=True)
        for user in (self.user, outsider, staff, None):
            self.client.force_authenticate(user)
            self.assertIn(self.client.post(f'{self.url}{row.pk}/outcome/', payload,
                                           format='json').status_code, (403, 404))
        self.professional.review_status = 'suspended'
        self.professional.save()
        self.client.force_authenticate(self.professional.user)
        self.assertIn(self.client.post(f'{self.url}{row.pk}/outcome/', payload,
                                       format='json').status_code, (403, 404))
        self.assertFalse(models.ConsultationCompletion.objects.exists())

    def test_closed_period_keeps_original_allocation_and_sends_late_entry_to_review(self):
        row = self.paid()
        period = models.RemunerationPeriod.objects.create(
            professional=self.professional,
            starts_at=datetime(2027, 1, 1, tzinfo=BRASILIA), start_inclusive=True,
            ends_at=datetime(2027, 1, 20, 17, tzinfo=BRASILIA),
            invoice_deadline_at=datetime(2027, 1, 21, tzinfo=BRASILIA),
            expected_payment_date='2027-02-05',
            closed_at=datetime(2027, 1, 20, 17, 30, tzinfo=BRASILIA),
        )
        self.assertEqual(self.finish(row).status_code, 200)
        entry = models.RemunerationEntry.objects.get()
        self.assertEqual(entry.period_id, period.pk)
        self.assertEqual(entry.status, 'review')
        self.assertEqual(entry.review_reason, 'late_recording')
        period.refresh_from_db()
        self.assertIsNotNone(period.closed_at)

    def test_financial_alert_is_never_treated_as_released_remuneration(self):
        row = self.paid()
        row.needs_review = True
        row.save()
        self.assertEqual(self.finish(row).status_code, 200)
        entry = models.RemunerationEntry.objects.get()
        self.assertEqual((entry.status, entry.review_reason), ('review', 'financial_alert'))

    def test_pre_2027_completion_is_preserved_without_calendar_backfill(self):
        row = self.paid()
        row.starts_at = datetime(2026, 12, 20, 10, tzinfo=BRASILIA)
        row.ends_at = row.starts_at + timedelta(minutes=50)
        row.blocked_until = row.ends_at + timedelta(minutes=15)
        row.save()
        self.assertEqual(self.finish(row, row.ends_at.isoformat()).status_code, 200)
        entry = models.RemunerationEntry.objects.get()
        self.assertIsNone(entry.period_id)
        self.assertEqual((entry.status, entry.review_reason), ('review', 'before_calendar'))

    def test_client_cannot_inject_amount_actor_cycle_or_review_status(self):
        row = self.paid()
        for field in ('amount_cents', 'recorded_by', 'period', 'status'):
            self.assertEqual(self.finish(row, **{field: 1}).status_code, 400)
        self.assertFalse(models.RemunerationEntry.objects.exists())

    def test_naive_datetime_direct_service_is_rejected(self):
        from . import bookings
        row = self.paid()
        self.now.return_value = row.ends_at + timedelta(seconds=1)
        with self.assertRaises(ValidationError):
            bookings.record_outcome(row, self.professional.user, row.revision, 'completed',
                                    actual_ended_at=datetime(2027, 1, 20, 10, 50))
        row.refresh_from_db()
        self.assertEqual(row.status, 'confirmed')

    def test_transaction_rolls_back_outcome_and_completion_if_ledger_fails(self):
        row = self.paid()
        revision = row.revision
        with patch('apps.patients.remuneration.record_entry', side_effect=RuntimeError), \
                self.assertRaises(RuntimeError):
            self.finish(row)
        row.refresh_from_db()
        self.assertEqual(row.status, 'confirmed')
        self.assertEqual(row.revision, revision)
        self.assertFalse(models.ConsultationCompletion.objects.exists())
        self.assertFalse(row.events.filter(kind='completed').exists())

    def test_unique_completion_and_valid_entry_states_are_enforced_by_database(self):
        row = self.paid()
        self.assertEqual(self.finish(row).status_code, 200)
        completion = models.ConsultationCompletion.objects.get()
        entry = models.RemunerationEntry.objects.get()
        with self.assertRaises(IntegrityError), transaction.atomic():
            models.ConsultationCompletion.objects.create(
                consultation=row, ended_at=completion.ended_at,
                recorded_by=self.professional.user, consultation_revision=2,
            )
        for invalid in ({'status': 'paid'}, {'status': 'review', 'review_reason': ''},
                        {'period': None}, {'currency': 'USD'}):
            with self.subTest(invalid=invalid), self.assertRaises(IntegrityError), \
                    transaction.atomic():
                models.RemunerationEntry.objects.filter(pk=entry.pk).update(**invalid)

    def test_csrf_is_required_and_completion_cannot_be_overwritten(self):
        row = self.paid()
        csrf_client = APIClient(enforce_csrf_checks=True)
        csrf_client.force_login(self.professional.user)
        self.assertEqual(csrf_client.post(f'{self.url}{row.pk}/outcome/', {
            'revision': row.revision, 'outcome': 'completed',
            'actual_ended_at': row.ends_at.isoformat(),
        }, format='json').status_code, 403)
        self.assertEqual(self.finish(row).status_code, 200)
        self.assertEqual(self.finish(row, '2027-01-20T17:30:00-03:00').status_code, 409)
        self.assertEqual(models.ConsultationCompletion.objects.get().ended_at,
                         datetime(2027, 1, 20, 17, tzinfo=BRASILIA))

    def test_asaas_refund_flag_requires_review_even_with_historical_paid_status(self):
        row = self.paid()
        models.AsaasSandboxPayment.objects.create(
            consultation=row, customer_id='cus_synthetic', due_date='2027-01-20',
            financial_status='refunded',
        )
        self.assertEqual(self.finish(row).status_code, 200)
        entry = models.RemunerationEntry.objects.get()
        self.assertEqual(entry.review_reason, 'financial_alert')


class RemunerationConcurrencyTests(TransactionTestCase):
    client_class = APIClient
    reserve = test_bookings.BookingTests.reserve
    paid = test_bookings.BookingTests.paid
    setUp = RemunerationTests.setUp

    @skipUnlessDBFeature('has_select_for_update')
    def test_simultaneous_outcomes_create_only_one_completion_and_entry(self):
        row = self.paid()
        self.now.return_value = row.ends_at + timedelta(seconds=1)
        barrier = Barrier(2)

        def attempt(_):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(self.professional.user)
                barrier.wait(timeout=10)
                return client.post(f'{self.url}{row.pk}/outcome/', {
                    'revision': row.revision, 'outcome': 'completed',
                    'actual_ended_at': row.ends_at.isoformat(),
                }, format='json').status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, range(2)))
        self.assertEqual(sorted(results), [200, 409])
        self.assertEqual(models.ConsultationCompletion.objects.count(), 1)
        self.assertEqual(models.RemunerationEntry.objects.count(), 1)
