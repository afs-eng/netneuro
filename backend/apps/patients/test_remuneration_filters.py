import uuid
from datetime import datetime, timedelta

from rest_framework.test import APITestCase

from . import models, test_remuneration_closing
from .payout_calendar import BRASILIA, cycle_for_completion
from .test_care import professional


class RemunerationFilterTests(APITestCase):
    setUp = test_remuneration_closing.ClosingTests.setUp
    reserve = test_remuneration_closing.ClosingTests.reserve
    paid = test_remuneration_closing.ClosingTests.paid
    finish = test_remuneration_closing.ClosingTests.finish
    prepare = test_remuneration_closing.ClosingTests.prepare
    close = test_remuneration_closing.ClosingTests.close
    base = test_remuneration_closing.ClosingTests.base
    own = test_remuneration_closing.ClosingTests.own

    def add_entry(self, source, owner, month=1, amount=4000, review=False):
        ended = datetime(2027, month, 20, 16, tzinfo=BRASILIA)
        self.now.return_value = max(self.now.return_value, ended + timedelta(hours=2))
        row = models.Consultation.objects.get(pk=source.pk)
        row.pk, row.checkout_reference = None, uuid.uuid4()
        row.direct_professional = owner
        row.starts_at, row.ends_at = ended - timedelta(minutes=50), ended
        row.blocked_until, row.needs_review = ended + timedelta(minutes=15), review
        row.save()
        completion = models.ConsultationCompletion.objects.create(
            consultation=row, ended_at=ended, recorded_by=owner.user, consultation_revision=2)
        cycle = cycle_for_completion(ended)
        period, _ = models.RemunerationPeriod.objects.get_or_create(
            professional=owner, ends_at=cycle.ends_at, defaults={
                'starts_at': cycle.starts_at, 'start_inclusive': cycle.start_inclusive,
                'invoice_deadline_at': cycle.invoice_deadline_at,
                'expected_payment_date': cycle.expected_payment_date})
        return models.RemunerationEntry.objects.create(
            completion=completion, period=period, amount_cents=amount, status='pending')

    def test_search_name_crp_professional_and_cycle_intersect(self):
        row, entry = self.prepare()
        other = professional('filter-other')
        other.display_name = 'Aurora fictícia'
        other.save()
        match = self.add_entry(row, other, amount=3700)
        self.add_entry(row, other, month=2)
        for search in ('Aurora', other.crp):
            data = self.client.get(self.base, {'search': search, 'cycle': '2027-01'}).data
            self.assertEqual(data['count'], 1)
            self.assertEqual(data['results'][0]['id'], match.period_id)
            self.assertEqual(data['summary']['current_totals']['included_cents'], 3700)
        data = self.client.get(self.base, {'professional': self.professional.pk,
                                          'cycle': '2027-01'}).data
        self.assertEqual([p['id'] for p in data['results']], [entry.period_id])
        empty = self.client.get(self.base, {'professional': other.pk, 'search': 'not-found'}).data
        self.assertEqual(empty['count'], 0)
        self.assertEqual(empty['summary']['current_totals']['included_cents'], 0)

    def test_open_closed_and_current_review_are_not_payment_states(self):
        row, entry = self.prepare()
        self.assertEqual(self.close(entry).status_code, 200)
        other = professional('filter-review')
        alert = self.add_entry(row, other, review=True)
        self.assertEqual(self.client.get(self.base, {'status': 'open'}).data['count'], 1)
        closed = self.client.get(self.base, {'status': 'closed'}).data
        self.assertEqual(closed['results'][0]['id'], entry.period_id)
        review = self.client.get(self.base, {'status': 'review'}).data
        self.assertEqual(review['count'], 1)
        self.assertEqual(review['results'][0]['id'], alert.period_id)
        self.assertTrue(review['results'][0]['has_current_review'])
        row.needs_review = True
        row.save()
        data = self.client.get(self.base).data['summary']
        self.assertEqual((data['open_count'], data['closed_count'], data['review_period_count']),
                         (1, 1, 2))
        self.assertEqual(data['historical_totals']['included_cents'], 4000)
        self.assertEqual(data['current_totals']['included_cents'], 0)
        self.assertEqual(data['current_totals']['blocked_cents'], 8000)
        self.assertEqual(data['payment_state'], 'not_released')

    def test_summary_covers_all_filtered_pages_without_multiplying_receipts(self):
        row, _ = self.prepare()
        for i in range(25):
            self.add_entry(row, professional(f'summary-owner-{i}'))
        for i in range(2):
            models.PaymentReceipt.objects.create(
                consultation=row, provider='synthetic-filter', payment_id=f'review-{i}',
                amount_cents=10000, currency='BRL', paid_at=self.now.return_value, result='review')
        first = self.client.get(self.base).data
        second = self.client.get(self.base, {'page': 2}).data
        self.assertEqual((first['count'], first['pages'], len(first['results'])), (26, 2, 25))
        self.assertEqual(len(second['results']), 1)
        self.assertEqual(first['summary'], second['summary'])
        self.assertEqual(first['summary']['current_totals']['included_cents'], 100000)
        self.assertEqual(first['summary']['current_totals']['blocked_cents'], 4000)

    def test_summary_classification_matches_detail_for_receipts_asaas_and_ledger(self):
        row, entry = self.prepare()
        for source in ('receipt', 'asaas', 'ledger'):
            owner = professional(f'alert-{source}')
            alert = self.add_entry(row, owner)
            consultation = alert.completion.consultation
            if source == 'receipt':
                models.PaymentReceipt.objects.create(
                    consultation=consultation, provider='synthetic', payment_id=source,
                    amount_cents=10000, currency='BRL', paid_at=self.now.return_value,
                    result='review')
            elif source == 'asaas':
                models.AsaasSandboxPayment.objects.create(
                    consultation=consultation, customer_id='cus_synthetic_filters',
                    due_date='2027-01-20', financial_status='refunded')
            else:
                alert.status, alert.review_reason = 'review', 'late_recording'
                alert.save()
            listed = self.client.get(self.base, {'professional': owner.pk}).data
            detail = self.client.get(f'{self.base}{alert.period_id}/').data
            self.assertEqual(listed['summary']['current_totals'], detail['current_totals'])
            self.assertEqual(listed['summary']['review_period_count'], 1)
        self.assertEqual(self.client.get(self.base, {'professional': self.professional.pk})
                         .data['summary']['current_totals']['included_cents'], entry.amount_cents)

    def test_outside_snapshot_and_legacy_closed_period_are_distinguished(self):
        row, entry = self.prepare()
        self.assertEqual(self.close(entry).status_code, 200)
        late = self.add_entry(row, self.professional)
        late.status, late.review_reason = 'review', 'late_recording'
        late.save()
        other = self.add_entry(row, professional('legacy-filter'))
        other.period.closed_at = self.now.return_value
        other.period.save()
        data = self.client.get(self.base).data['summary']
        self.assertEqual(data['outside_closure_count'], 1)
        self.assertEqual(data['outside_closure_cents'], 4000)
        self.assertEqual(data['closed_without_snapshot_count'], 1)
        self.assertEqual(data['historical_totals']['included_cents'], 4000)

    def test_private_filter_cannot_expand_scope_or_affect_direct_detail(self):
        row, entry = self.prepare()
        other = professional('scope-other')
        foreign = self.add_entry(row, other, review=True)
        self.client.force_authenticate(self.professional.user)
        for query in ({'professional': other.pk}, {'search': other.display_name}):
            self.assertEqual(self.client.get(self.own, query).status_code, 400)
        data = self.client.get(self.own, {'cycle': '2027-01'}).data
        self.assertEqual(data['summary']['period_count'], 1)
        self.assertEqual(data['summary']['current_totals']['included_cents'], 4000)
        self.assertEqual(self.client.get(f'{self.own}{foreign.period_id}/').status_code, 404)
        self.assertEqual(self.client.get(f'{self.own}{entry.period_id}/',
                                        {'status': 'closed'}).status_code, 200)
        self.assertEqual(self.client.get(self.own, {'status': 'review'}).data['count'], 0)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get(self.base, {'status': 'review'}).status_code, 403)

    def test_invalid_unknown_and_repeated_filters_are_rejected(self):
        self.prepare()
        for query in ({'cycle': '2027-13'}, {'cycle': '2026-12'}, {'cycle': '2027-1'},
                      {'cycle': 'garbage'}, {'status': 'paid'}, {'professional': 0},
                      {'search': 'x' * 151}, {'unknown': 'value'}, {'page': 0}):
            with self.subTest(query=query):
                self.assertEqual(self.client.get(self.base, query).status_code, 400)
        self.assertEqual(self.client.get(f'{self.base}?status=open&status=closed').status_code, 400)
