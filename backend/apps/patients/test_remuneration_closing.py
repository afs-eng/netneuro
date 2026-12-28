import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import IntegrityError, close_old_connections, connections, transaction
from django.test import TransactionTestCase, skipUnlessDBFeature
from rest_framework.test import APIClient, APITestCase

from . import models, test_remuneration
from .test_care import professional


class ClosingTests(APITestCase):
    setUp = test_remuneration.RemunerationTests.setUp
    reserve = test_remuneration.RemunerationTests.reserve
    paid = test_remuneration.RemunerationTests.paid
    finish = test_remuneration.RemunerationTests.finish
    base = '/api/v1/management/remuneration/'
    own = '/api/v1/me/professional/remuneration/'

    def prepare(self):
        row = self.paid()
        self.assertEqual(self.finish(row).status_code, 200)
        entry = models.RemunerationEntry.objects.get(completion__consultation=row)
        self.staff = get_user_model().objects.create_user(username='closing-staff', is_staff=True)
        self.staff.user_permissions.add(*Permission.objects.filter(
            codename__in=['view_remuneration_finance', 'close_remuneration_period']))
        self.client.force_authenticate(self.staff)
        return row, entry

    def close(self, entry, **extra):
        url = f'{self.base}{entry.period_id}/'
        preview = self.client.get(url)
        self.assertEqual(preview.status_code, 200, preview.data)
        payload = {'confirmation': preview.data.get('confirmation', '[]'), **extra}
        return self.client.post(url, payload, format='json')

    def test_close_freezes_amount_actor_and_items_without_payment_and_retry_is_idempotent(self):
        row, entry = self.prepare()
        entry.amount_cents = 3700
        entry.save()
        response = self.close(entry)
        self.assertEqual(response.status_code, 200, response.data)
        closure = models.RemunerationClosure.objects.get()
        self.assertEqual(closure.actor, self.staff)
        self.assertEqual((closure.included_count, closure.included_cents), (1, 3700))
        self.assertEqual((closure.blocked_count, closure.blocked_cents), (0, 0))
        self.assertEqual(closure.items.get().amount_cents, 3700)
        self.assertEqual(self.close(entry).status_code, 200)
        self.assertEqual(models.RemunerationClosure.objects.count(), 1)
        row.refresh_from_db()
        self.assertEqual(row.payment_status, 'paid')
        self.assertEqual(response.data['payment_state'], 'not_released')

    def test_exact_cutoff_and_future_are_rejected(self):
        _, entry = self.prepare()
        for instant in (entry.period.ends_at - timedelta(seconds=1), entry.period.ends_at):
            self.now.return_value = instant
            self.assertEqual(self.close(entry).status_code, 409)
        self.assertFalse(models.RemunerationClosure.objects.exists())

    def test_alert_after_accrual_is_revalidated_and_separated(self):
        row, entry = self.prepare()
        models.PaymentReceipt.objects.create(consultation=row, provider='synthetic',
                                            payment_id='review', amount_cents=10000,
                                            currency='BRL', paid_at=self.now.return_value,
                                            result='review')
        response = self.close(entry)
        self.assertEqual(response.status_code, 200, response.data)
        closure = models.RemunerationClosure.objects.get()
        self.assertEqual((closure.included_count, closure.blocked_count), (0, 1))
        self.assertEqual(closure.items.get().reason, 'financial_alert')
        self.assertEqual(closure.blocked_cents, 4000)
        entry.refresh_from_db()
        self.assertEqual(entry.period_id, closure.period_id)

    def test_changed_preview_requires_new_confirmation(self):
        row, entry = self.prepare()
        url = f'{self.base}{entry.period_id}/'
        confirmation = self.client.get(url).data['confirmation']
        row.needs_review = True
        row.save()
        response = self.client.post(url, {'confirmation': confirmation}, format='json')
        self.assertEqual(response.status_code, 409)
        self.assertFalse(models.RemunerationClosure.objects.exists())

    def test_later_alert_does_not_rewrite_closed_total_and_is_visible_in_statement(self):
        row, entry = self.prepare()
        self.assertEqual(self.close(entry).status_code, 200)
        row.needs_review = True
        row.save()
        self.client.force_authenticate(self.professional.user)
        data = self.client.get(f'{self.own}{entry.period_id}/').data
        self.assertEqual(data['closure']['included_cents'], 4000)
        self.assertEqual(data['results'][0]['current_reason'], 'financial_alert')
        self.assertEqual(data['results'][0]['closing_state'], 'included')
        self.assertNotIn('actor_id', data['closure'])
        for forbidden in ('cpf', 'patient_name', 'demand', 'content', 'email'):
            self.assertNotIn(forbidden, str(data))

    def test_late_entry_preserves_original_cycle_and_does_not_enter_snapshot(self):
        row, entry = self.prepare()
        self.assertEqual(self.close(entry).status_code, 200)
        completion = models.ConsultationCompletion.objects.get(consultation=row)
        # Outra conclusão sintética independente, pelo mesmo caminho de serviço.
        from .remuneration import record_entry
        other = models.Consultation.objects.get(pk=row.pk)
        other.pk = None
        other.checkout_reference = uuid.uuid4()
        other.save()
        late = models.ConsultationCompletion.objects.create(
            consultation=other, ended_at=completion.ended_at,
            recorded_by=self.professional.user, consultation_revision=2)
        late_entry = record_entry(late, other, self.professional)
        self.assertEqual(late_entry.review_reason, 'late_recording')
        self.assertEqual(late_entry.period_id, entry.period_id)
        self.client.force_authenticate(self.professional.user)
        data = self.client.get(f'{self.own}{entry.period_id}/').data
        self.assertEqual(data['closure']['included_cents'], 4000)
        self.assertEqual(data['outside_closure_count'], 1)
        self.assertEqual(len(data['results']), 2)

    def test_permissions_ownership_csrf_and_input_are_enforced(self):
        _, entry = self.prepare()
        url = f'{self.base}{entry.period_id}/'
        for user in (None, self.user, self.professional.user,
                     get_user_model().objects.create_user(username='unprivileged', is_staff=True)):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(self.base).status_code, 403)
            self.assertEqual(self.client.post(url, {}, format='json').status_code, 403)
            if user != self.professional.user:
                self.assertEqual(self.client.get(self.own).status_code, 403)
        outsider = professional('statement-outsider')
        self.client.force_authenticate(outsider.user)
        self.assertEqual(self.client.get(f'{self.own}{entry.period_id}/').status_code, 404)
        self.assertEqual(self.client.get(self.own).data['count'], 0)
        self.professional.review_status = 'suspended'
        self.professional.save()
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.get(f'{self.own}{entry.period_id}/').status_code, 200)
        self.assertEqual(self.client.post(f'{self.own}{entry.period_id}/', {}).status_code, 405)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.close(entry, amount_cents=1).status_code, 400)
        csrf = APIClient(enforce_csrf_checks=True)
        csrf.force_login(self.staff)
        self.assertEqual(csrf.post(url, {'confirmation': 'x'}, format='json').status_code, 403)
        self.staff.user_permissions.remove(Permission.objects.get(
            codename='close_remuneration_period'))
        self.staff = get_user_model().objects.get(pk=self.staff.pk)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {'confirmation': 'x'}, format='json')
        self.assertEqual(response.status_code, 403)

    def test_twenty_one_entries_total_840_and_snapshot_constraints(self):
        row, entry = self.prepare()
        for _ in range(20):
            other = models.Consultation.objects.get(pk=row.pk)
            other.pk, other.checkout_reference = None, uuid.uuid4()
            other.save()
            completion = models.ConsultationCompletion.objects.create(
                consultation=other, ended_at=entry.completion.ended_at,
                recorded_by=self.professional.user, consultation_revision=2)
            models.RemunerationEntry.objects.create(
                completion=completion, period=entry.period, amount_cents=4000, status='pending')
        self.assertEqual(self.close(entry).status_code, 200)
        closure = models.RemunerationClosure.objects.get()
        self.assertEqual((closure.included_count, closure.included_cents), (21, 84000))
        self.assertEqual(closure.items.count(), 21)
        with self.assertRaises(IntegrityError), transaction.atomic():
            models.RemunerationClosure.objects.create(
                period=entry.period, actor=self.staff, included_count=0, included_cents=0,
                blocked_count=0, blocked_cents=0)
        with self.assertRaises(IntegrityError), transaction.atomic():
            models.RemunerationClosingItem.objects.create(
                closure=closure, entry=entry, amount_cents=4000, reason='')
        with self.assertRaises(IntegrityError), transaction.atomic():
            closure.items.filter(entry=entry).update(reason='paid')
        url = f'{self.base}{entry.period_id}/'
        self.assertEqual(self.client.patch(url, {}).status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)

    def test_mixed_entries_and_asaas_alert_preserve_pending_amounts(self):
        row, entry = self.prepare()
        other = models.Consultation.objects.get(pk=row.pk)
        other.pk, other.checkout_reference = None, uuid.uuid4()
        other.save()
        completion = models.ConsultationCompletion.objects.create(
            consultation=other, ended_at=entry.completion.ended_at,
            recorded_by=self.professional.user, consultation_revision=2)
        models.RemunerationEntry.objects.create(
            completion=completion, period=entry.period, amount_cents=4000, status='pending')
        models.AsaasSandboxPayment.objects.create(
            consultation=other, customer_id='cus_synthetic_closing', due_date='2027-01-20',
            financial_status='refunded')
        self.assertEqual(self.close(entry).status_code, 200)
        closure = models.RemunerationClosure.objects.get()
        self.assertEqual((closure.included_count, closure.blocked_count), (1, 1))
        self.assertEqual((closure.included_cents, closure.blocked_cents), (4000, 4000))

    def test_pagination_no_cache_inactive_access_and_invalid_confirmation(self):
        _, entry = self.prepare()
        url = f'{self.base}{entry.period_id}/'
        response = self.client.get(url)
        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(self.client.post(url, {'confirmation': 'invented'},
                                          format='json').status_code, 409)
        self.assertEqual(self.client.get(f'{url}?page=invalid').status_code, 400)
        self.client.force_authenticate(self.professional.user)
        self.professional.user.is_active = False
        self.professional.user.save()
        self.assertEqual(self.client.get(self.own).status_code, 403)
        self.assertFalse(models.RemunerationClosure.objects.exists())

    def test_historical_closed_period_cannot_be_reopened_or_snapshotted(self):
        _, entry = self.prepare()
        entry.period.closed_at = self.now.return_value
        entry.period.save()
        self.assertEqual(self.close(entry).status_code, 409)
        self.assertFalse(models.RemunerationClosure.objects.exists())

    def test_paginated_statement_totals_cover_all_entries(self):
        row, entry = self.prepare()
        for _ in range(25):
            other = models.Consultation.objects.get(pk=row.pk)
            other.pk, other.checkout_reference = None, uuid.uuid4()
            other.save()
            completion = models.ConsultationCompletion.objects.create(
                consultation=other, ended_at=entry.completion.ended_at,
                recorded_by=self.professional.user, consultation_revision=2)
            models.RemunerationEntry.objects.create(
                completion=completion, period=entry.period, amount_cents=4000, status='pending')
        url = f'{self.base}{entry.period_id}/'
        data = self.client.get(url).data
        self.assertEqual((data['pages'], data['count'], len(data['results'])), (2, 26, 25))
        self.assertEqual(data['current_totals']['included_cents'], 104000)
        self.assertEqual(len(self.client.get(f'{url}?page=2').data['results']), 1)
        self.assertEqual(self.close(entry).status_code, 200)
        self.assertEqual(models.RemunerationClosure.objects.get().items.count(), 26)

    def test_rollback_does_not_leave_partial_closure(self):
        _, entry = self.prepare()
        with patch('apps.patients.remuneration_closing.RemunerationClosingItem.objects.bulk_create',
                   side_effect=RuntimeError), self.assertRaises(RuntimeError):
            self.close(entry)
        entry.period.refresh_from_db()
        self.assertIsNone(entry.period.closed_at)
        self.assertFalse(models.RemunerationClosure.objects.exists())

    def test_unallocated_entries_are_visible_but_not_closeable(self):
        _, entry = self.prepare()
        entry.period = None
        entry.status = 'review'
        entry.review_reason = 'before_calendar'
        entry.save()
        self.client.force_authenticate(self.professional.user)
        self.assertEqual(self.client.get(self.own).data['unallocated_count'], 1)
        data = self.client.get(f'{self.own}unallocated/').data
        self.assertEqual(data['results'][0]['current_reason'], 'before_calendar')
        self.assertIsNone(data['period'])


class ClosingConcurrencyTests(TransactionTestCase):
    client_class = APIClient
    setUp = ClosingTests.setUp
    reserve = ClosingTests.reserve
    paid = ClosingTests.paid
    finish = ClosingTests.finish
    prepare = ClosingTests.prepare
    base = ClosingTests.base

    @skipUnlessDBFeature('has_select_for_update')
    def test_simultaneous_closings_are_idempotent(self):
        _, entry = self.prepare()
        url = f'{self.base}{entry.period_id}/'
        confirmation = self.client.get(url).data['confirmation']
        barrier = Barrier(2)

        def attempt(_):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(self.staff)
                barrier.wait(timeout=10)
                return client.post(url, {'confirmation': confirmation}, format='json').status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(attempt, range(2))), [200, 200])
        self.assertEqual(models.RemunerationClosure.objects.count(), 1)
        self.assertEqual(models.RemunerationClosingItem.objects.count(), 1)

    @skipUnlessDBFeature('has_select_for_update')
    def test_completion_racing_close_is_in_new_preview_or_late_not_lost(self):
        from . import bookings
        row, entry = self.prepare()
        other = models.Consultation.objects.get(pk=row.pk)
        other.pk, other.checkout_reference = None, uuid.uuid4()
        other.status = 'confirmed'
        other.starts_at += timedelta(hours=2)
        other.ends_at += timedelta(hours=2)
        other.blocked_until += timedelta(hours=2)
        other.save()
        url = f'{self.base}{entry.period_id}/'
        confirmation = self.client.get(url).data['confirmation']
        barrier = Barrier(2)

        def attempt(action):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                if action == 'finish':
                    bookings.record_outcome(other, self.professional.user, other.revision,
                                            'completed', actual_ended_at=other.ends_at)
                    return 200
                client = APIClient()
                client.force_authenticate(self.staff)
                return client.post(url, {'confirmation': confirmation}, format='json').status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            status, _ = list(pool.map(attempt, ['close', 'finish']))
        new_entry = models.RemunerationEntry.objects.get(completion__consultation=other)
        self.assertEqual(new_entry.period_id, entry.period_id)
        if status == 200:
            self.assertEqual(new_entry.review_reason, 'late_recording')
            self.assertFalse(hasattr(new_entry, 'closing_item'))
            self.assertEqual(models.RemunerationClosure.objects.get().included_count, 1)
        else:
            self.assertEqual(status, 409)
            self.assertEqual(new_entry.status, 'pending')
            self.assertFalse(models.RemunerationClosure.objects.exists())
