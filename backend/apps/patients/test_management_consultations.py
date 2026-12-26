from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import Permission
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import (
    AsaasSandboxPayment,
    CareRelationship,
    Consultation,
    ConsultationEvent,
    Patient,
    PaymentReceipt,
)
from .test_care import professional


class ManagementConsultationTests(APITestCase):
    url = '/api/v1/management/consultations/'

    def setUp(self):
        self.user = User.objects.create_user(
            username='synthetic-owner', email='test@example.invalid',
        )
        self.patient = Patient.objects.create(
            account=self.user, full_name='Paciente privado fictício', birth_date='1990-01-01',
            phone='+5511999990000', cpf_digest='a' * 64,
        )
        self.professional = professional('synthetic-professional')
        self.operator = User.objects.create_user(username='synthetic-support', is_staff=True)

    def authorize(self):
        self.operator.user_permissions.add(Permission.objects.get(
            codename='view_consultation_queue', content_type__app_label='patients',
        ))
        self.operator = User.objects.get(pk=self.operator.pk)
        self.client.force_authenticate(self.operator)

    def row(self, **changes):
        start = timezone.now() + timedelta(days=2)
        return Consultation.objects.create(**{
            'direct_patient': self.patient, 'direct_professional': self.professional,
            'starts_at': start, 'ends_at': start + timedelta(minutes=50),
            'blocked_until': start + timedelta(minutes=65),
            'expires_at': timezone.now() + timedelta(minutes=15),
            'policy_version': 'synthetic', 'needs_review': True, **changes,
        })

    def receipt(self, row, key='private-payment-id', **changes):
        return PaymentReceipt.objects.create(**{
            'consultation': row, 'provider': 'synthetic-test', 'payment_id': key,
            'amount_cents': 10000, 'currency': 'BRL', 'paid_at': timezone.now(),
            'result': 'review', **changes,
        })

    def test_separate_permission_required_for_queue_and_detail(self):
        row = self.row()
        reviewer = User.objects.create_user(username='synthetic-reviewer', is_staff=True)
        reviewer.user_permissions.add(*Permission.objects.filter(
            codename__in=['view_review_queue', 'view_mail_monitor'],
        ))
        for user in (None, self.user, self.professional.user, self.operator, reviewer):
            self.client.force_authenticate(user)
            for url in (self.url, f'{self.url}{row.pk}/'):
                self.assertEqual(self.client.get(url).status_code, 403)
        self.authorize()
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.operator.is_staff = False
        self.operator.save()
        self.assertEqual(self.client.get(f'{self.url}{row.pk}/').status_code, 403)

    def test_asaas_refund_is_financial_review_without_erasing_historical_paid(self):
        self.authorize()
        row = self.row(status='confirmed', payment_status='paid')
        AsaasSandboxPayment.objects.create(
            consultation=row, customer_id='cus_synthetic', payment_id='pay_synthetic',
            due_date=timezone.localdate(), financial_status='refunded',
        )
        result = self.client.get(self.url, {'category': 'payment_review'}).data
        self.assertEqual(result['count'], 1)
        self.assertEqual(result['results'][0]['payment_status'], 'review')
        self.assertEqual(result['results'][0]['asaas_financial_status'], 'refunded')
        row.refresh_from_db()
        self.assertEqual(row.payment_status, 'paid')

    def test_only_pending_rows_and_disjoint_categories_without_duplicate_receipts(self):
        self.authorize()
        self.row()
        self.row(status='cancelled', needs_review=False, payment_status='refund_requested')
        self.row(status='patient_absent', needs_review=False, payment_status='paid')
        self.row(status='cancelled', needs_review=False, payment_status='review')
        duplicate = self.row(status='confirmed', needs_review=False, payment_status='paid')
        self.receipt(duplicate, key='private-one')
        self.receipt(duplicate, key='private-two')
        normal = self.row(status='confirmed', payment_status='paid', needs_review=False)
        self.row(expires_at=timezone.now() - timedelta(minutes=1), needs_review=False)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 5)
        self.assertEqual(response.data['counts'], {
            'payment_review': 2, 'refund_requested': 1, 'absence': 1, 'operational': 1,
        })
        self.assertNotIn(normal.pk, [row['id'] for row in response.data['results']])
        self.assertEqual(self.client.get(f'{self.url}{normal.pk}/').status_code, 404)
        filtered = self.client.get(self.url, {'category': 'payment_review'}).data
        self.assertEqual(filtered['count'], 2)
        self.assertEqual(filtered['counts']['refund_requested'], 1)

    def test_legacy_and_direct_participants_and_expired_display(self):
        self.authorize()
        legacy = CareRelationship.objects.create(
            patient=self.patient, professional=self.professional,
        )
        row = self.row(relationship=legacy, direct_patient=None, direct_professional=None,
                       expires_at=timezone.now() - timedelta(minutes=1))
        result = self.client.get(f'{self.url}{row.pk}/').data
        self.assertEqual(result['patient_id'], self.patient.pk)
        self.assertEqual(result['professional_id'], self.professional.pk)
        self.assertEqual(result['status'], 'expired')
        filtered = self.client.get(self.url, {'professional_id': self.professional.pk,
                                              'consultation_id': row.pk}).data
        self.assertEqual(filtered['count'], 1)

    def test_safe_detail_projection_and_independent_history_pagination(self):
        self.authorize()
        row = self.row()
        for _ in range(22):
            ConsultationEvent.objects.create(consultation=row, actor=self.user,
                                            kind='payment_review', revision=1,
                                            starts_at=row.starts_at, ends_at=row.ends_at)
        ConsultationEvent.objects.create(consultation=row, actor=self.user,
                                        kind='contact_allowed', revision=1,
                                        starts_at=row.starts_at, ends_at=row.ends_at)
        for index in range(21):
            self.receipt(row, key=f'private-payment-{index}')
        response = self.client.get(f'{self.url}{row.pk}/', {'events_page': 2, 'receipts_page': 2})
        self.assertEqual(response.status_code, 200)
        self.assertIn('no-store', response['Cache-Control'])
        data = response.data
        self.assertEqual(len(data['events']['results']), 2)
        self.assertEqual(data['events']['count'], 22)
        self.assertEqual(len(data['receipts']['results']), 1)
        for private in (self.patient.full_name, self.patient.phone, self.patient.cpf_digest,
                        self.user.email, str(row.checkout_reference), 'private-payment-',
                        'contact_allowed', 'professional_cents', 'relationship_id'):
            self.assertNotIn(private, str(data))
        self.assertEqual(set(data['receipts']['results'][0]),
                         {'id', 'provider', 'amount_cents', 'currency', 'paid_at', 'result'})
        self.assertEqual(
            set(data['events']['results'][0]),
            {'id', 'kind', 'revision', 'created_at', 'starts_at', 'ends_at', 'actor_id'},
        )

    @override_settings(BOOKINGS_ENABLED=False)
    def test_read_only_even_with_booking_disabled_and_no_external_effects(self):
        self.authorize()
        row = self.row()
        before = list(Consultation.objects.values())
        with (patch('apps.patients.bookings.apply_verified_payment') as payment,
              patch('apps.accounts.tasks.send_mail') as mail):
            self.assertEqual(self.client.get(self.url).status_code, 200)
            self.assertEqual(self.client.get(f'{self.url}{row.pk}/').status_code, 200)
            for url in (self.url, f'{self.url}{row.pk}/'):
                for method in ('post', 'patch', 'delete'):
                    response = getattr(self.client, method)(url, {'needs_review': False},
                                                           format='json')
                    self.assertEqual(response.status_code, 405)
            payment.assert_not_called()
            mail.assert_not_called()
        self.assertEqual(list(Consultation.objects.values()), before)
        self.assertFalse(ConsultationEvent.objects.exists())
        self.assertFalse(PaymentReceipt.objects.exists())

    def test_list_pagination_validation_and_bounded_queries(self):
        admin = User.objects.create_superuser(username='synthetic-admin')
        self.client.force_authenticate(admin)
        for _ in range(23):
            self.row()
        with self.assertNumQueries(3):
            response = self.client.get(self.url, {'page': 2})
        self.assertEqual(response.data['pages'], 2)
        self.assertEqual(len(response.data['results']), 3)
        self.assertIn('no-store', response['Cache-Control'])
        for params in ({'category': 'anything'}, {'professional_id': 0}, {'page': 0},
                       {'consultation_id': 2**64}, {'patient_name': 'not-allowed'}):
            self.assertEqual(self.client.get(self.url, params).status_code, 400)
        for params in ({'events_page': 0}, {'receipts_page': 0}, {'category': 'absence'}):
            pk = Consultation.objects.first().pk
            self.assertEqual(self.client.get(f'{self.url}{pk}/', params).status_code, 400)
