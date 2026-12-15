from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from django.contrib.auth.models import Permission
from django.db import connections
from django.test import TransactionTestCase, skipUnlessDBFeature
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.patients import test_bookings

from . import tests
from .models import ProfessionalReview


def reviewer(name):
    user = User.objects.create_user(username=name, is_staff=True)
    user.user_permissions.add(*Permission.objects.filter(
        content_type__app_label='professionals',
        codename__in=['view_review_queue', 'decide_review'],
    ))
    return user


class ReviewTests(APITestCase):
    create_professional = tests.ProfessionalAPITests.create_professional

    def setUp(self):
        self.profile = self.create_professional(whatsapp_phone='+5511999990000')
        self.queue = reverse('review-queue')
        self.url = reverse('review-detail', args=[self.profile.pk])
        self.operator = reviewer('reviewer')
        self.data = {'status': 'approved', 'revision': 1, 'reason': 'Análise fictícia',
                     'checked_crp': self.profile.crp}

    def test_permissions_and_read_only_access(self):
        for user in (None, self.profile.user, User.objects.create_user(username='patient'),
                     User.objects.create_user(username='staff', is_staff=True)):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(self.queue).status_code, 403)
            self.assertEqual(self.client.get(self.url).status_code, 403)
            self.assertEqual(self.client.post(self.url, self.data, format='json').status_code, 403)
        self.operator.user_permissions.remove(Permission.objects.get(codename='decide_review'))
        self.client.force_authenticate(self.operator)
        result = self.client.get(self.url)
        self.assertIn('no-store', result['Cache-Control'])
        self.assertFalse(result.data['can_decide'])
        self.assertNotIn(self.profile.whatsapp_phone, str(result.data))
        self.assertNotIn(self.profile.user.email, str(result.data))
        self.assertEqual(self.client.post(self.url, self.data, format='json').status_code, 403)
        self.assertFalse(ProfessionalReview.objects.exists())

    def test_queue_filter_and_admin_labels(self):
        self.create_professional(review_status='suspended')
        admin = User.objects.create_superuser(username='technical')
        self.client.force_login(admin)
        page = self.client.get(reverse('admin:accounts_user_changelist'))
        self.assertContains(page, 'Administrador (superusuário)')
        self.assertContains(page, 'Sem cadastro assistencial')
        result = self.client.get(self.queue, {'status': 'pending', 'search': self.profile.crp})
        self.assertEqual(result.data['counts'], {'pending': 1, 'approved': 0, 'suspended': 1})
        self.assertEqual(result.data['count'], 1)
        self.assertEqual(result.data['results'][0]['id'], self.profile.pk)
        self.assertEqual(self.client.get(self.queue, {'status': 'other'}).status_code, 400)

    def test_decision_checks_revision_crp_and_csrf_and_audits_reopening(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.operator)
        self.assertEqual(client.post(self.url, self.data, format='json').status_code, 403)
        token = client.get(reverse('auth-csrf')).data['csrfToken']

        def send(**changes):
            return client.post(self.url, self.data | changes, format='json', HTTP_X_CSRFTOKEN=token)

        for invalid in ({'reason': ' '}, {'checked_crp': '00/000000'}, {'user': self.operator.pk},
                        {'crp_verified_at': '2020-01-01'}, {'status': 'pending'}):
            self.assertEqual(send(**invalid).status_code, 400)
        result = send()
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.data['history'][0]['actor_id'], self.operator.pk)
        self.assertEqual(send(status='suspended').status_code, 409)
        self.assertEqual(self.profile.reviews.count(), 1)
        public = self.client.get(reverse('professional-list'))
        self.assertEqual(public.data['count'], 1)
        self.assertNotIn(self.data['reason'], str(public.data))
        self.client.force_authenticate(self.profile.user)
        result = self.client.patch(reverse('professional-self'), {
            'revision': 2, 'bio': 'Alteração fictícia',
        }, format='json')
        self.assertEqual(result.data['review_status'], 'pending')
        self.assertEqual(self.profile.reviews.first().source, 'profile')

    def test_no_self_review_or_approval_of_inactive_accounts(self):
        owner = self.profile.user
        owner.is_staff = owner.is_superuser = True
        owner.save()
        self.client.force_authenticate(owner)
        self.assertEqual(self.client.post(self.url, self.data, format='json').status_code, 403)
        owner.is_active = False
        owner.save()
        self.client.force_authenticate(self.operator)
        self.assertEqual(self.client.post(self.url, self.data, format='json').status_code, 400)
        self.assertFalse(ProfessionalReview.objects.exists())


class SuspensionTests(APITestCase):
    setUp = test_bookings.BookingTests.setUp
    reserve = test_bookings.BookingTests.reserve
    paid = test_bookings.BookingTests.paid

    def test_suspension_flags_confirmed_visits_without_exposing_or_cancelling_them(self):
        row = self.paid()
        self.client.force_authenticate(reviewer('operator'))
        url = reverse('review-detail', args=[self.professional.pk])
        result = self.client.post(url, {
            'status': 'suspended', 'revision': self.professional.revision, 'reason': 'Teste',
        }, format='json')
        self.assertEqual(result.data['confirmed_visits'], 1)
        self.assertNotIn(self.patient.full_name, str(result.data))
        row.refresh_from_db()
        self.assertEqual((row.status, row.payment_status), ('confirmed', 'paid'))
        self.assertEqual(self.client.get(reverse('professional-list')).data['count'], 0)


class ConcurrentReviewTests(TransactionTestCase):
    create_professional = tests.ProfessionalAPITests.create_professional

    @skipUnlessDBFeature('has_select_for_update')
    def test_two_reviewers_only_one_decision(self):
        profile = self.create_professional()
        url = reverse('review-detail', args=[profile.pk])
        ready = Barrier(2)

        def decide(status):
            try:
                client = APIClient()
                client.force_authenticate(User.objects.create_superuser(username=status))
                ready.wait(timeout=10)
                return client.post(url, {
                    'status': status, 'revision': 1, 'reason': 'Teste', 'checked_crp': profile.crp,
                }, format='json').status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(decide, ['approved', 'suspended'])), [200, 409])
        self.assertEqual(profile.reviews.count(), 1)
