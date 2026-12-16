import json
import re
from datetime import timedelta
from unittest.mock import patch

from django.core import mail
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.patients import test_bookings
from apps.patients.bookings import change_consultation

from . import test_email_auth
from .models import MailJob, User
from .notifications import queue_consultation
from .tasks import deliver_mail


@override_settings(MAIL_ENABLED=True, DEFAULT_FROM_EMAIL='test@example.invalid')
class CodeTests(APITestCase):
    setUp = test_email_auth.EmailAuthTests.setUp
    csrf = test_email_auth.EmailAuthTests.csrf
    register = test_email_auth.EmailAuthTests.register
    login = test_email_auth.EmailAuthTests.login

    def post(self, kind, **data):
        return self.client.post(f'/api/v1/auth/{kind}/', {
            'email': self.payload['email'], **data,
        }, format='json', **self.csrf())

    def code(self):
        deliver_mail()
        return re.search(r'\b\d{8}\b', mail.outbox[-1].body)[0]

    def test_verify_then_reset_only_once_and_invalidate_old_session(self):
        self.assertEqual(self.register().status_code, 201)
        verification = self.code()
        self.assertEqual(self.post('verify-email', code=verification).status_code, 403)
        self.assertEqual(self.login().status_code, 200)
        self.assertEqual(self.post('verify-email', code=verification).status_code, 204)
        self.assertTrue(self.client.get('/api/v1/me/profile/').data['email_verified'])
        self.assertEqual(self.post('reset').status_code, 202)
        self.post('reset')
        code = self.code()
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(self.post('reset', code=code, password='1').status_code, 400)
        data = {'code': code, 'password': 'New-Strong-599!'}
        self.assertEqual(self.post('reset', **data).status_code, 204)
        self.assertEqual(self.client.get('/api/v1/me/').status_code, 403)
        self.assertEqual(self.post('reset', **data).status_code, 400)
        self.assertEqual(self.login(password=data['password']).status_code, 200)

    def test_generic_response_and_csrf(self):
        self.register()
        self.assertEqual(self.client.post('/api/v1/auth/reset/', {}).status_code, 403)
        for address in (self.payload['email'], 'absent@example.invalid'):
            self.assertEqual(self.post('reset', email=address).status_code, 202)
        self.assertFalse(MailJob.objects.filter(kind='reset').exists())

    def test_verification_reports_cooldown_without_creating_another_code(self):
        self.register()
        self.login()
        first = MailJob.objects.get()
        with patch('django.utils.timezone.now', return_value=first.created + timedelta(seconds=20)):
            response = self.post('verify-email')
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.data['status'], 'minute_limit')
        self.assertEqual(response.data['retry_after'], 40)
        self.assertEqual(MailJob.objects.count(), 1)
        with patch('django.utils.timezone.now', return_value=first.created + timedelta(minutes=1)):
            response = self.post('verify-email')
        self.assertEqual(response.data['status'], 'queued')
        self.assertEqual(response.data['retry_after'], 60)
        self.assertEqual(MailJob.objects.count(), 2)

    def test_hour_limit_counts_failed_sends_and_expires(self):
        self.register()
        self.login()
        start = MailJob.objects.get().created
        for minute in range(1, 5):
            with patch('django.utils.timezone.now', return_value=start + timedelta(minutes=minute)):
                self.post('verify-email')
        MailJob.objects.update(due=None)
        with patch('django.utils.timezone.now', return_value=start + timedelta(minutes=5)):
            response = self.post('verify-email')
        self.assertEqual(response.data['status'], 'hour_limit')
        self.assertEqual(response.data['retry_after'], 55 * 60)
        self.assertEqual(MailJob.objects.count(), 5)
        with patch('django.utils.timezone.now', return_value=start + timedelta(hours=1)):
            response = self.post('verify-email')
        self.assertEqual(response.data['status'], 'queued')

    def test_reset_response_remains_identical_despite_account_and_limits(self):
        self.register()
        self.login()
        self.post('verify-email', code=self.code())
        responses = [self.post('reset'), self.post('reset'),
                     self.post('reset', email='absent@example.invalid')]
        for response in responses:
            self.assertEqual(response.status_code, 202)
            self.assertIsNone(response.data)
            self.assertNotIn('Retry-After', response)

    @override_settings(EMAIL_BACKEND='apps.accounts.brevo.BrevoBackend', BREVO_API_KEY='fake')
    @patch('apps.accounts.brevo.HTTPSConnection')
    def test_brevo_accepts_individual_verification_once(self, connection):
        self.register()
        client = connection.return_value
        client.getresponse.return_value.status = 201
        call_command('process_mail')
        deliver_mail()
        connection.assert_called_once_with('api.brevo.com', timeout=10)
        request = client.request.call_args
        self.assertEqual(request.args, ('POST', '/v3/smtp/email'))
        self.assertEqual(request.kwargs['headers']['api-key'], 'fake')
        body = json.loads(request.kwargs['body'])
        self.assertEqual(body['to'], [{'email': self.payload['email']}])
        self.assertNotIn(self.payload['password'], str(body))
        self.assertIsNotNone(MailJob.objects.get().sent)
        self.login()
        code = re.search(r'\b\d{8}\b', body['textContent'])[0]
        self.assertEqual(self.post('verify-email', code=code).status_code, 204)

    @override_settings(EMAIL_BACKEND='apps.accounts.brevo.BrevoBackend', BREVO_API_KEY='fake')
    @patch('apps.accounts.brevo.HTTPSConnection')
    def test_brevo_retries_rate_limit_but_stops_on_invalid_key(self, connection):
        self.register()
        response = connection.return_value.getresponse.return_value
        response.status = 429
        with self.assertLogs('apps.accounts.tasks') as logs:
            deliver_mail()
            self.assertIsNotNone(MailJob.objects.get().due)
            response.status = 401
            later = timezone.now() + timedelta(minutes=1)
            with patch('django.utils.timezone.now', return_value=later):
                deliver_mail()
        self.assertIsNone(MailJob.objects.get().sent)
        self.assertIsNone(MailJob.objects.get().due)
        self.assertNotIn('fake', str(logs.output))
        self.assertNotIn(self.payload['email'], str(logs.output))

    def test_wrong_attempts_exhaust_code(self):
        self.register()
        self.login()
        code = self.code()
        wrong = '11111111' if code != '11111111' else '22222222'
        for _ in range(5):
            self.assertEqual(self.post('verify-email', code=wrong).status_code, 400)
        self.assertEqual(self.post('verify-email', code=code).status_code, 400)

    def test_expiry_and_retry(self):
        self.register()
        self.login()
        with patch('apps.accounts.tasks.send_mail', side_effect=OSError):
            deliver_mail()
        self.assertFalse(mail.outbox)
        now = timezone.now()
        with patch('django.utils.timezone.now', return_value=now + timedelta(minutes=1)):
            code = self.code()
        with patch('django.utils.timezone.now', return_value=now + timedelta(minutes=16)):
            self.assertEqual(self.post('verify-email', code=code).status_code, 400)

    def test_email_change_invalidates_reset(self):
        self.register()
        self.login()
        self.post('verify-email', code=self.code())
        self.post('reset')
        code = self.code()
        path = '/api/v1/me/profile/'
        result = self.client.patch(path, {
            'revision': self.client.get(path).data['revision'],
            'current_password': self.payload['password'], 'email': 'new@example.invalid',
        }, format='json', **self.csrf())
        self.assertFalse(result.data['email_verified'])
        self.assertEqual(self.post('reset', code=code, password='New-Strong-599!').status_code, 400)
        self.assertFalse(User.objects.get().email_verified)
        deliver_mail()
        self.assertEqual(mail.outbox[-1].to, ['new@example.invalid'])


@override_settings(MAIL_ENABLED=True, DEFAULT_FROM_EMAIL='test@example.invalid')
class BookingMailTests(APITestCase):
    reserve = test_bookings.BookingTests.reserve
    paid = test_bookings.BookingTests.paid

    def setUp(self):
        test_bookings.BookingTests.setUp(self)
        for user in (self.user, self.professional.user):
            user.email = f'user{user.pk}@example.invalid'
            user.verified_digest = user.email_digest
            user.save()

    def test_delivery_is_individual_and_reminders_are_not_duplicated(self):
        row = self.paid()
        queue_consultation(row.events.get(kind='payment_confirmed'))
        deliver_mail()
        deliver_mail()
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual({m.to[0] for m in mail.outbox},
                         {self.user.email, self.professional.user.email})
        for m in mail.outbox:
            self.assertEqual(len(m.to), 1)
            self.assertNotIn(self.patient.phone, m.body)
            self.assertNotIn(self.patient.full_name, m.body)
        with patch('django.utils.timezone.now', return_value=row.starts_at - timedelta(hours=1)):
            deliver_mail()
            deliver_mail()
        self.assertEqual(sum('Lembrete' in m.body for m in mail.outbox), 2)

    def test_changes_suppress_stale_confirmation_and_reminders(self):
        row = self.paid()
        row = change_consultation(row, self.user, row.revision, 'reschedule',
                                  row.starts_at + timedelta(minutes=65))
        deliver_mail()
        self.assertEqual(len(mail.outbox), 2)
        self.assertTrue(all('remarcado' in m.body for m in mail.outbox))
        change_consultation(row, self.user, row.revision, 'cancel')
        deliver_mail()
        with patch('django.utils.timezone.now', return_value=row.starts_at):
            deliver_mail()
        self.assertEqual(len(mail.outbox), 4)
        self.assertTrue(all('cancelado' in m.body for m in mail.outbox[2:]))

    def test_changed_or_unverified_address_gets_no_booking_mail(self):
        self.user.verified_digest = ''
        self.user.save()
        self.paid()
        User.objects.filter(pk=self.professional.user_id).update(email='new@example.invalid')
        deliver_mail()
        self.assertFalse(mail.outbox)
