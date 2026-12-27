"""Aceite integrado local: sessões/CSRF reais; só os transportes externos são simulados."""

import re
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import Permission
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import MailJob, User
from apps.accounts.tasks import process_batch
from apps.professionals.models import Professional

from .models import CareRelationship, Consultation, PaymentReceipt


@override_settings(
    MAIL_ENABLED=True, EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    DEFAULT_FROM_EMAIL='test@example.invalid', PAYPAL_SANDBOX_CLIENT_ID='synthetic-id',
    PAYPAL_SANDBOX_CLIENT_SECRET='synthetic-secret',
    PAYPAL_SANDBOX_MERCHANT_ID='SYNTHETICSELLER',
    PAYPAL_SANDBOX_RETURN_ORIGIN='http://localhost:3000',
)
class IntegratedJourneyTests(APITestCase):
    password = 'Jornada-ficticia-482!'
    base = '/api/v1/me/consultations/'
    queue = '/api/v1/management/consultations/'

    def send(self, client, path, data, status=200, method='post'):
        token = client.get('/api/v1/auth/csrf/').data['csrfToken']
        response = getattr(client, method)(
            path, data, format='json', HTTP_X_CSRFTOKEN=token,
        )
        # Não incluir corpos com códigos, tokens ou dados pessoais no diagnóstico.
        self.assertEqual(response.status_code, status, f'{method.upper()} {path}')
        return response

    def login(self, client, email, password=None):
        self.send(client, '/api/v1/auth/login/', {
            'email': email, 'password': password or self.password,
        })

    def register(self, email, role, **extra):
        client = APIClient(enforce_csrf_checks=True)
        self.send(client, '/api/v1/auth/register/', {
            'first_name': 'Jornada', 'last_name': role, 'email': email,
            'password': self.password, 'role': role, **extra,
        }, status=201)
        self.login(client, email)
        process_batch()
        code = re.search(r'\b\d{8}\b', next(
            message.body for message in reversed(mail.outbox) if message.to == [email]
        ))[0]
        self.send(client, '/api/v1/auth/verify-email/', {'email': email, 'code': code},
                  status=204)
        self.assertTrue(client.get('/api/v1/me/profile/').data['email_verified'])
        return client

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.patient = self.register('patient@example.invalid', 'patient', patient={
            'cpf': '52998224725', 'phone': '11999990000', 'birth_date': '1990-01-01',
        })
        self.professional = self.register('professional@example.invalid', 'professional',
                                          crp='00/999999', specialty='Teste', approach='Teste')
        self.profile = Professional.objects.get()
        self.assertEqual(self.patient.get('/api/v1/professionals/').data['count'], 0)
        # Só o operador e suas permissões são provisionados fora dos endpoints públicos.
        operator = User.objects.create_user(
            username='synthetic-operator', email='operator@example.invalid',
            password=self.password, is_staff=True,
        )
        operator.user_permissions.add(*Permission.objects.filter(codename__in=[
            'view_review_queue', 'decide_review', 'view_mail_monitor', 'view_consultation_queue',
        ]))
        self.operator = APIClient(enforce_csrf_checks=True)
        self.login(self.operator, operator.email)
        self.send(self.operator, f'/api/v1/management/reviews/{self.profile.pk}/', {
            'revision': 1, 'status': 'approved', 'reason': 'Aceite exclusivamente fictício',
            'checked_crp': self.profile.crp,
        })
        self.assertEqual(self.patient.get('/api/v1/professionals/').data['count'], 1)
        self.send(self.professional, '/api/v1/me/professional/scheduling/', {
            'revision': 0, 'session_duration_minutes': 50, 'break_minutes': 15,
        }, method='patch')
        day = timezone.localdate() + timedelta(days=3)
        self.day = day.isoformat()
        self.send(self.professional, '/api/v1/me/professional/availability/', {
            'revision': 0, 'weekly': [], 'exceptions': [{
                'date': self.day, 'windows': [{'start': '10:00', 'end': '18:00'}],
            }],
        }, method='patch')
        self.calendar = f'/api/v1/professionals/{self.profile.pk}/availability/'
        self.start = self.slots()[0]['starts_at']

    def slots(self):
        return self.patient.get(self.calendar, {'start': self.day, 'end': self.day}) \
            .data['days'][0]['slots']

    def paid_booking(self):
        response = self.send(self.patient, self.base, {
            'professional': self.profile.pk, 'starts_at': self.start,
            'policy_version': '2026-12-08',
        }, status=201)
        pk = response.data['id']
        self.assertEqual(response.data['status'], 'reserved')
        self.assertNotIn(self.start, [slot['starts_at'] for slot in self.slots()])
        self.assertEqual(self.professional.get(self.base).data['count'], 0)
        row = Consultation.objects.get(pk=pk)
        order = {
            'id': 'SYNTHETICORDER1', 'intent': 'CAPTURE', 'status': 'APPROVED',
            'purchase_units': [{
                'custom_id': str(row.checkout_reference),
                'amount': {'value': '100.00', 'currency_code': 'BRL'},
                'payee': {'merchant_id': 'SYNTHETICSELLER'},
                'payments': {'captures': [{
                    'id': 'SYNTHETICCAPTURE1', 'status': 'COMPLETED',
                    'amount': {'value': '100.00', 'currency_code': 'BRL'},
                    'create_time': timezone.now().isoformat(),
                }]},
            }],
            'links': [{'rel': 'payer-action', 'href':
                       'https://www.sandbox.paypal.com/checkoutnow?token=SYNTHETICORDER1'}],
        }

        def transport(method, path, **kwargs):
            if path.endswith('/capture'):
                order['status'] = 'COMPLETED'
            return order

        with patch('apps.patients.paypal.PayPalClient.request', side_effect=transport) as request:
            self.send(self.patient, f'{self.base}{pk}/checkout/', {})
            row.refresh_from_db()
            self.assertEqual(row.status, 'reserved')
            self.assertFalse(PaymentReceipt.objects.exists())
            self.send(self.patient, f'{self.base}{pk}/verify-payment/', {})
            self.send(self.patient, f'{self.base}{pk}/verify-payment/', {})
            captures = [call for call in request.call_args_list
                        if call.args[1].endswith('/capture')]
            self.assertEqual(len(captures), 1)
            self.assertTrue(captures[0].kwargs['request_id'])
        self.assertEqual(PaymentReceipt.objects.count(), 1)
        self.assertFalse(CareRelationship.objects.exists())
        for client in (self.patient, self.professional):
            data = client.get(f'{self.base}{pk}/').data
            self.assertEqual((data['status'], data['payment_status']), ('confirmed', 'paid'))
            self.assertEqual(client.get(self.queue).status_code, 403)
        self.assertEqual(self.operator.get(self.queue).data['count'], 0)
        self.assertEqual(self.operator.get(f'{self.base}{pk}/').status_code, 404)
        process_batch()
        monitor = self.operator.get('/api/v1/management/mail/').data
        self.assertEqual(monitor['counts']['accepted'], 2)
        self.assertEqual(monitor['counts']['queued'], 2)  # Lembretes futuros.
        self.assertNotIn('patient@example.invalid', str(monitor))
        row.refresh_from_db()
        return row

    def test_complete_visit_notifies_both_parties_without_clinical_or_financial_side_effects(self):
        row = self.paid_booking()
        self.send(self.patient, f'{self.base}{row.pk}/contact/', {}, status=409)
        new_start = self.slots()[0]['starts_at']
        self.send(self.patient, f'{self.base}{row.pk}/reschedule/', {
            'revision': row.revision, 'starts_at': new_start,
        })
        self.assertIn(self.start, [slot['starts_at'] for slot in self.slots()])
        row.refresh_from_db()
        self.profile.refresh_from_db()
        self.send(self.professional, '/api/v1/me/professional/', {
            'revision': self.profile.revision, 'whatsapp_phone': '+5511999990001',
        }, method='patch')
        self.send(self.patient, f'{self.base}{row.pk}/contact-consent/', {
            'revision': row.revision, 'decision': 'allow',
        })
        row.refresh_from_db()
        with patch('django.utils.timezone.now', return_value=row.starts_at - timedelta(minutes=5)):
            for client in (self.patient, self.professional):
                response = self.send(client, f'{self.base}{row.pk}/contact/', {})
                self.assertEqual(response.data['channel'], 'whatsapp')
                self.assertIn('no-store', response['Cache-Control'])
        with patch('django.utils.timezone.now', return_value=row.ends_at + timedelta(seconds=1)):
            result = self.send(self.professional, f'{self.base}{row.pk}/outcome/', {
                'revision': row.revision, 'outcome': 'completed',
                'actual_ended_at': row.ends_at.isoformat(),
            })
        self.assertEqual(result.data['status'], 'completed')
        self.assertFalse(result.data['needs_review'])
        self.assertFalse(CareRelationship.objects.exists())
        self.assertEqual(self.operator.get(self.queue).data['count'], 0)
        self.assertEqual(PaymentReceipt.objects.count(), 1)

    def test_professional_absence_enters_management_without_executing_refund(self):
        row = self.paid_booking()
        with patch('django.utils.timezone.now', return_value=row.ends_at + timedelta(seconds=1)):
            self.send(self.professional, f'{self.base}{row.pk}/outcome/', {
                'revision': row.revision, 'outcome': 'professional_absent',
            })
        detail = self.operator.get(f'{self.queue}{row.pk}/').data
        self.assertEqual(detail['category'], 'refund_requested')
        self.assertEqual(detail['payment_status'], 'refund_requested')
        self.assertEqual(detail['status'], 'professional_absent')
        self.assertEqual(detail['receipts']['count'], 1)
        self.assertIn(
            'professional_absent', [event['kind'] for event in detail['events']['results']],
        )
        self.assertNotIn('patient@example.invalid', str(detail))
        self.assertNotIn('checkout_reference', detail)
        self.send(self.operator, f'{self.queue}{row.pk}/', {'needs_review': False}, status=405)

    def test_patient_cancellation_and_password_recovery_keep_consistent_state(self):
        row = self.paid_booking()
        self.send(self.patient, f'{self.base}{row.pk}/cancel/', {'revision': row.revision})
        self.assertEqual(self.operator.get(self.queue).data['counts']['refund_requested'], 1)
        self.assertIn(self.start, [slot['starts_at'] for slot in self.slots()])
        process_batch()
        self.assertEqual(MailJob.objects.filter(kind='cancel', sent__isnull=False).count(), 2)
        self.send(self.patient, '/api/v1/auth/reset/', {'email': 'patient@example.invalid'},
                  status=202)
        process_batch()
        code = re.search(r'\b\d{8}\b', mail.outbox[-1].body)[0]
        data = {'email': 'patient@example.invalid', 'code': code, 'password': 'Nova-jornada-599!'}
        self.send(self.patient, '/api/v1/auth/reset/', data, status=204)
        self.assertEqual(self.patient.get('/api/v1/me/').status_code, 403)
        self.send(self.patient, '/api/v1/auth/reset/', data, status=400)
        self.login(self.patient, data['email'], password=data['password'])
        self.assertEqual(self.patient.get(f'{self.base}{row.pk}/').data['status'], 'cancelled')
