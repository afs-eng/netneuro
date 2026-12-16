from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth.models import Permission
from django.db import connection
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from .brevo import BrevoRejected
from .models import MailJob, User
from .notifications import queue_code
from .tasks import process_batch


class MailMonitorTests(APITestCase):
    url = '/api/v1/management/mail/'

    def setUp(self):
        self.owner = User.objects.create_user(username='synthetic', email='test@example.invalid')
        self.operator = User.objects.create_user(username='mail-operator', is_staff=True)

    def authorize(self):
        self.operator.user_permissions.add(Permission.objects.get(codename='view_mail_monitor'))
        self.operator = User.objects.get(pk=self.operator.pk)
        self.client.force_authenticate(self.operator)

    def job(self, **kwargs):
        return MailJob.objects.create(user=self.owner, kind='verify',
                                      fingerprint='synthetic-fingerprint', **kwargs)

    def test_permission_is_separate_from_staff_and_professional_review(self):
        self.job()
        reviewer = User.objects.create_user(username='reviewer', is_staff=True)
        reviewer.user_permissions.add(Permission.objects.get(codename='view_review_queue'))
        for user in (None, self.owner, reviewer, self.operator):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(self.url).status_code, 403)
        self.authorize()
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.operator.is_active = False
        self.operator.save()
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_permission_without_staff_does_not_grant_access(self):
        self.owner.user_permissions.add(Permission.objects.get(codename='view_mail_monitor'))
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_statuses_filters_pagination_and_minimal_no_store_response(self):
        self.authorize()
        now = timezone.now()
        jobs = [self.job(), self.job(attempts=1), self.job(sent=now, due=None),
                self.job(due=None, processing_result='rejected'),
                self.job(due=None, processing_result='exhausted'),
                self.job(due=None, processing_result='obsolete'),
                self.job(due=None, processing_result='superseded'), self.job(due=None)]
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('no-store', response['Cache-Control'])
        self.assertEqual(response.data['counts'], {
            'queued': 1, 'working': 1, 'accepted': 1, 'rejected': 1,
            'exhausted': 1, 'discarded': 2, 'stopped': 1,
        })
        self.assertNotIn(self.owner.email, str(response.data))
        self.assertNotIn('synthetic-fingerprint', str(response.data))
        for row in response.data['results']:
            self.assertEqual(set(row), {'id', 'account_id', 'kind', 'status', 'created',
                                        'due', 'accepted_at', 'attempts'})
        result = self.client.get(self.url, {'status': 'accepted', 'account_id': self.owner.pk})
        self.assertEqual(result.data['count'], 1)
        self.assertEqual(result.data['results'][0]['id'], jobs[2].pk)
        self.assertEqual(result.data['counts']['queued'], 1)
        self.assertEqual(self.client.get(self.url, {'account_id': 999999}).data['count'], 0)
        for _ in range(20):
            self.job()
        page = self.client.get(self.url, {'page': 2}).data
        self.assertEqual(page['pages'], 2)
        self.assertEqual(len(page['results']), 8)
        for params in ({'status': 'delivered'}, {'account_id': 0}, {'account_id': 2**64},
                       {'page': 0}, {'email': 'x'}):
            self.assertEqual(self.client.get(self.url, params).status_code, 400)

    def test_read_only_does_not_change_or_send_jobs(self):
        self.authorize()
        row = self.job()
        before = list(MailJob.objects.values())
        with patch('apps.accounts.tasks.send_mail') as send:
            self.client.get(self.url)
            for method in ('post', 'patch', 'delete'):
                response = getattr(self.client, method)(self.url, {'id': row.pk}, format='json')
                self.assertEqual(response.status_code, 405)
            send.assert_not_called()
        self.assertEqual(list(MailJob.objects.values()), before)


@override_settings(MAIL_ENABLED=True, DEFAULT_FROM_EMAIL='test@example.invalid')
class MailProcessingResultTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='synthetic', email='test@example.invalid')
        queue_code(self.user, 'verify')
        self.job = MailJob.objects.get()

    def test_database_default_preserves_inserts_from_previous_worker_version(self):
        with connection.cursor() as cursor:
            cursor.execute(
                'INSERT INTO accounts_mailjob '
                '(user_id, kind, fingerprint, created, due, attempts, failures) '
                'VALUES (%s, %s, %s, %s, %s, %s, %s)',
                [self.user.pk, 'verify', 'synthetic-old-writer', timezone.now(),
                 timezone.now(), 0, 0],
            )
        old = MailJob.objects.get(fingerprint='synthetic-old-writer')
        self.assertEqual(old.processing_result, '')

    def test_rejection_records_only_safe_category(self):
        with patch('apps.accounts.tasks.send_mail', side_effect=BrevoRejected('private response')):
            with self.assertLogs('apps.accounts.tasks') as logs:
                process_batch()
        self.job.refresh_from_db()
        self.assertEqual(self.job.processing_result, 'rejected')
        self.assertIsNone(self.job.due)
        self.assertNotIn('private response', str(logs.output))
        with patch('django.utils.timezone.now',
                   return_value=self.job.created + timedelta(minutes=1)):
            queue_code(self.user, 'verify')
        self.job.refresh_from_db()
        self.assertEqual(self.job.processing_result, 'rejected')

    def test_transient_retry_then_exhaustion(self):
        with patch('apps.accounts.tasks.send_mail', side_effect=OSError('private response')):
            with self.assertLogs('apps.accounts.tasks'):
                process_batch()
                self.job.refresh_from_db()
                self.assertIsNotNone(self.job.due)
                self.assertEqual(self.job.processing_result, '')
                MailJob.objects.update(attempts=3, due=timezone.now())
                process_batch()
        self.job.refresh_from_db()
        self.assertIsNone(self.job.due)
        self.assertEqual(self.job.processing_result, 'exhausted')

    def test_obsolete_and_superseded_are_not_mislabeled_as_failure(self):
        with patch('django.utils.timezone.now',
                   return_value=self.job.created + timedelta(minutes=16)):
            process_batch()
            self.job.refresh_from_db()
            self.assertEqual(self.job.processing_result, 'obsolete')
            queue_code(self.user, 'verify')
        self.job.refresh_from_db()
        self.assertEqual(self.job.processing_result, 'obsolete')
        pending = MailJob.objects.latest('pk')
        with patch('django.utils.timezone.now',
                   return_value=pending.created + timedelta(minutes=1)):
            queue_code(self.user, 'verify')
        pending.refresh_from_db()
        self.assertEqual(pending.processing_result, 'superseded')
