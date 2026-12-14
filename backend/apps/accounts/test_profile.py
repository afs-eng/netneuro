from django.core.cache import cache
from rest_framework.test import APIClient, APITestCase

from apps.patients.models import GuardianProfile, Patient

from .models import User


class ProfileTests(APITestCase):
    url = '/api/v1/me/profile/'

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = APIClient(enforce_csrf_checks=True)
        self.user = User.objects.create_user(
            username='profile-test', password='Synthetic!42', first_name='Teste',
            last_name='Local', email='test@example.invalid',
        )
        self.patient = Patient.objects.create(
            account=self.user, full_name='Teste Local', birth_date='1990-01-01',
            phone='+5511999990000', cpf_digest='a' * 64,
        )
        self.client.force_login(self.user)
        self.initial = self.client.get(self.url)
        self.assertEqual(self.initial.status_code, 200)

    def save(self, **fields):
        token = self.client.get('/api/v1/auth/csrf/').data['csrfToken']
        return self.client.patch(self.url, {
            'revision': self.initial.data['revision'], 'current_password': 'Synthetic!42', **fields,
        }, format='json', HTTP_X_CSRFTOKEN=token)

    def test_self_update_persists_and_new_email_is_login(self):
        self.assertIn('no-store', self.initial['Cache-Control'])
        self.assertNotIn('cpf_digest', self.initial.data)
        result = self.save(full_name='Ana de Teste', email='ana@example.invalid',
                           phone='(21) 99999-1111', birth_date='1991-02-03')
        self.assertEqual(result.status_code, 200, result.data)
        self.assertNotIn('current_password', result.data)
        self.assertEqual(result.data['phone'], '+5521999991111')
        self.assertEqual(self.client.get(self.url).data, result.data)
        self.patient.refresh_from_db()
        self.assertEqual(self.patient.full_name, 'Ana de Teste')
        self.assertEqual(str(self.patient.birth_date), '1991-02-03')
        self.assertEqual(self.save(full_name='Versão antiga').status_code, 409)
        self.client.logout()
        self.assertFalse(self.client.login(email='test@example.invalid', password='Synthetic!42'))
        self.assertTrue(self.client.login(email='ana@example.invalid', password='Synthetic!42'))

    def test_rejects_invalid_changes_and_privilege_fields(self):
        other = User.objects.create_user(username='other', email='other@example.invalid')
        for bad in ({'role': 'professional'}, {'id': other.pk}, {'is_staff': True},
                    {'cpf': '00000000000'}, {'current_password': 'wrong'}, {'phone': '12'},
                    {'birth_date': '2020-01-01'}, {'email': 'OTHER@example.invalid'}):
            result = self.save(full_name='Nome indevido', **bad)
            self.assertEqual(result.status_code, 400)
        self.assertEqual(self.client.get(self.url).data, self.initial.data)
        self.assertEqual(self.client.patch(self.url, {}, format='json').status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_guardian_edits_only_their_own_profile(self):
        guardian = User.objects.create_user(username='guardian-edit', role='guardian',
                                            password='Synthetic!42')
        GuardianProfile.objects.create(user=guardian, birth_date='1992-01-01')
        self.client.force_login(guardian)
        self.assertEqual(self.save(full_name='Outra pessoa').status_code, 409)
        self.initial = self.client.get(self.url)
        self.assertIsNone(self.initial.data['phone'])
        self.assertEqual(self.save(phone='11999990000').status_code, 400)
        result = self.save(full_name='Responsável Teste', birth_date='1992-02-02')
        self.assertEqual(result.data['birth_date'], '1992-02-02')
        self.assertFalse(Patient.objects.filter(account=guardian).exists())
