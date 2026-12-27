from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import IntegrityError, close_old_connections, connections, transaction
from django.test import TransactionTestCase, override_settings, skipUnlessDBFeature
from rest_framework.test import APIClient, APITestCase

from .asaas import AsaasRejected, AsaasUnavailable
from .models import AsaasSandboxCustomer, Patient
from .serializers import PatientContactInput

CPF = '52998224725'  # Somente exemplo sintético já utilizado nos testes do projeto.
URL = '/api/v1/me/payments/asaas/sandbox/customer/'
SANDBOX = dict(DEBUG=True, ASAAS_SANDBOX_ENABLED=True,
               ASAAS_SANDBOX_API_KEY='$aact_hmlg_synthetic-key', ASAAS_SANDBOX_CUSTOMER_ID='')


def setup_patient(test):
    form = PatientContactInput(data={'cpf': CPF, 'phone': '11999990000'})
    form.is_valid(raise_exception=True)
    test.user = get_user_model().objects.create_user(
        username='customer-patient', role='patient', first_name='Pessoa', last_name='Fictícia',
    )
    test.patient = Patient.objects.create(
        account=test.user, full_name='Pessoa Fictícia', birth_date='1990-01-01',
        **form.validated_data,
    )
    test.client.force_authenticate(test.user)


def customer_data(reference, **extra):
    return {'id': 'cus_individual', 'externalReference': reference, 'cpfCnpj': CPF,
            'deleted': False, **extra}


@override_settings(**SANDBOX)
@patch('apps.patients.asaas_customers.AsaasSandboxClient')
class AsaasCustomerTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        setup_patient(self)

    def transport(self, mock):
        client = mock.return_value
        client.find_customers.return_value = {'data': [], 'totalCount': 0, 'hasMore': False}
        client.create_customer.side_effect = lambda **kw: customer_data(kw['reference'])
        return client

    def test_regularization_creates_once_without_exposing_or_persisting_cpf(self, mock):
        client = self.transport(mock)
        response = self.client.post(URL, {'cpf': CPF}, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data, {'environment': 'sandbox', 'status': 'ready',
                                        'enabled': True})
        self.assertEqual(self.client.post(URL, {}, format='json').status_code, 200)
        client.create_customer.assert_called_once()
        self.assertEqual(set(client.create_customer.call_args.kwargs), {'name', 'cpf', 'reference'})
        self.assertEqual(client.create_customer.call_args.kwargs['name'], self.patient.full_name)
        binding = AsaasSandboxCustomer.objects.get()
        self.assertEqual(binding.customer_id, 'cus_individual')
        self.assertNotIn(CPF, str(AsaasSandboxCustomer.objects.values().get()))
        self.assertNotIn(CPF, str(Patient.objects.values().get()))
        self.assertNotIn('cus_individual', str(self.client.get(URL).data))

    def test_distinct_patients_with_same_name_get_distinct_customer_links(self, mock):
        client = self.transport(mock)
        self.assertEqual(self.client.post(URL, {'cpf': CPF}).status_code, 200)
        form = PatientContactInput(data={'cpf': '11144477735', 'phone': '11999990001'})
        form.is_valid(raise_exception=True)
        user = get_user_model().objects.create_user(username='second-patient', role='patient')
        Patient.objects.create(account=user, full_name=self.patient.full_name,
                               birth_date='1990-01-01', **form.validated_data)
        self.client.force_authenticate(user)
        client.create_customer.side_effect = lambda **kw: customer_data(
            kw['reference'], id='cus_second', cpfCnpj=kw['cpf'],
        )
        self.assertEqual(self.client.post(URL, {'cpf': '11144477735'}).status_code, 200)
        self.assertEqual(client.create_customer.call_count, 2)
        self.assertEqual(set(AsaasSandboxCustomer.objects.values_list('customer_id', flat=True)),
                         {'cus_individual', 'cus_second'})
        self.assertEqual(len(set(AsaasSandboxCustomer.objects.values_list('reference', flat=True))),
                         2)

    def test_registration_uses_original_cpf_only_after_commit(self, mock):
        self.transport(mock)
        self.patient.delete()
        self.user.delete()
        self.client.force_authenticate(None)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post('/api/v1/auth/register/', {
                'first_name': 'Nova', 'last_name': 'Pessoa Fictícia',
                'email': 'nova@example.invalid', 'password': 'Senha-ficticia-482!',
                'role': 'patient', 'patient': {'cpf': CPF, 'phone': '11999990000',
                                             'birth_date': '1990-01-01'},
            }, format='json')
            mock.assert_not_called()
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(AsaasSandboxCustomer.objects.get().status, 'ready')
        self.assertEqual(mock.return_value.create_customer.call_args.kwargs['cpf'], CPF)

    def test_registration_survives_provider_timeout(self, mock):
        self.transport(mock).create_customer.side_effect = AsaasUnavailable()
        self.patient.cpf_digest = None
        self.patient.save(update_fields=['cpf_digest'])
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.patch('/api/v1/me/patient/', {
                'cpf': CPF, 'phone': '11999990000',
            }, format='json')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertTrue(response.data['registration_complete'])
        self.assertEqual(AsaasSandboxCustomer.objects.get().status, 'uncertain')

    def test_timeout_or_process_interruption_never_reposts_even_when_search_empty(self, mock):
        client = self.transport(mock)
        client.create_customer.side_effect = AsaasUnavailable()
        self.assertEqual(self.client.post(URL, {'cpf': CPF}).status_code, 503)
        for _ in range(2):
            self.assertEqual(self.client.post(URL, {'cpf': CPF}).status_code, 409)
        client.create_customer.assert_called_once()
        binding = AsaasSandboxCustomer.objects.get()
        client.find_customers.return_value = {
            'data': [customer_data(str(binding.reference))], 'totalCount': 1, 'hasMore': False,
        }
        self.assertEqual(self.client.post(URL, {}).status_code, 200)
        client.create_customer.assert_called_once()

    def test_rejected_creation_can_retry_only_after_empty_search(self, mock):
        client = self.transport(mock)
        client.create_customer.side_effect = AsaasRejected()
        self.assertEqual(self.client.post(URL, {'cpf': CPF}).status_code, 409)
        self.assertEqual(AsaasSandboxCustomer.objects.get().status, 'rejected')
        client.create_customer.side_effect = lambda **kw: customer_data(kw['reference'])
        self.assertEqual(self.client.post(URL, {'cpf': CPF}).status_code, 200)
        self.assertEqual(client.create_customer.call_count, 2)

    def test_wrong_cpf_or_browser_provider_fields_never_call_provider(self, mock):
        for payload in ({'cpf': '11144477735'}, {'cpf': '00000000000'},
                        {'customer_id': 'cus_other'}, {'patient': self.patient.pk},
                        {'environment': 'production'}, {'status': 'ready'}):
            self.assertIn(self.client.post(URL, payload).status_code, (400, 409))
        mock.assert_not_called()

    def test_recovery_requires_unique_matching_cpf_reference_and_customer_prefix(self, mock):
        client = self.transport(mock)
        binding = AsaasSandboxCustomer.objects.create(patient=self.patient, status='uncertain')
        data = customer_data(str(binding.reference))
        for result in (
            {'data': [data] * 2, 'totalCount': 2, 'hasMore': False},
            {'data': [data], 'totalCount': 1, 'hasMore': True},
            *({'data': [{**data, **extra}], 'totalCount': 1, 'hasMore': False} for extra in (
                {'cpfCnpj': '11144477735'}, {'externalReference': 'wrong'},
                {'deleted': True}, {'id': 'pay_wrong'},
            )),
        ):
            client.find_customers.return_value = result
            self.assertEqual(self.client.post(URL, {}).status_code, 409)
        client.create_customer.assert_not_called()
        self.assertIsNone(AsaasSandboxCustomer.objects.get().customer_id)

    def test_anonymous_professional_guardian_and_csrf_are_blocked(self, mock):
        for role in ('professional', 'guardian'):
            other = get_user_model().objects.create_user(username=role, role=role, is_staff=True)
            self.client.force_authenticate(other)
            self.assertEqual(self.client.post(URL, {'cpf': CPF}).status_code, 403)
            self.assertEqual(self.client.get(URL).status_code, 403)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(URL, {'cpf': CPF}).status_code, 403)
        session = APIClient(enforce_csrf_checks=True)
        session.force_login(self.user)
        self.assertEqual(session.post(URL, {'cpf': CPF}).status_code, 403)
        mock.assert_not_called()

    def test_disabled_sandbox_never_sends_customer_or_uses_live(self, mock):
        for config in ({'ASAAS_SANDBOX_ENABLED': False}, {'DEBUG': False},
                       {'ASAAS_SANDBOX_API_KEY': '$aact_prod_synthetic'}):
            with override_settings(**config):
                self.assertEqual(self.client.post(URL, {'cpf': CPF}).status_code, 503)
                self.assertFalse(self.client.get(URL).data['enabled'])
        mock.assert_not_called()

    def test_rollback_discards_customer_registration(self, mock):
        from .asaas_customers import schedule_registration
        with self.captureOnCommitCallbacks(execute=True):
            try:
                with transaction.atomic():
                    schedule_registration(self.patient, CPF)
                    raise ValueError('synthetic rollback')
            except ValueError:
                pass
        mock.assert_not_called()

    def test_duplicate_account_data_never_creates_external_customer(self, mock):
        self.client.force_authenticate(None)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post('/api/v1/auth/register/', {
                'first_name': 'Outra', 'last_name': 'Pessoa Fictícia',
                'email': 'duplicada@example.invalid', 'password': 'Senha-ficticia-482!',
                'role': 'patient', 'patient': {'cpf': CPF, 'phone': '11999990000',
                                             'birth_date': '1990-01-01'},
            }, format='json')
        self.assertEqual(response.status_code, 400)
        mock.assert_not_called()
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_database_constraints_prevent_duplicate_and_inconsistent_bindings(self, mock):
        AsaasSandboxCustomer.objects.create(patient=self.patient, customer_id='cus_individual',
                                           status='ready')
        other = Patient.objects.create(full_name='Outra Pessoa Fictícia', birth_date='1990-01-01')
        for kwargs in ({'patient': self.patient},
                       {'patient': other, 'customer_id': 'cus_individual', 'status': 'ready'},
                       {'patient': other, 'status': 'ready'},
                       {'patient': other, 'status': 'uncertain', 'customer_id': 'cus_other'}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                AsaasSandboxCustomer.objects.create(**kwargs)
        mock.assert_not_called()

    def test_a_patient_cannot_select_another_patient_or_binding(self, mock):
        AsaasSandboxCustomer.objects.create(patient=self.patient, customer_id='cus_individual',
                                           status='ready')
        other = get_user_model().objects.create_user(username='outsider', role='patient')
        Patient.objects.create(account=other, full_name='Outra Pessoa Fictícia',
                               birth_date='1990-01-01')
        self.client.force_authenticate(other)
        self.assertEqual(self.client.get(URL).data['status'], 'missing')
        response = self.client.post(URL, {'cpf': CPF}, format='json')
        self.assertEqual(response.status_code, 409)
        self.assertEqual(AsaasSandboxCustomer.objects.count(), 1)
        mock.assert_not_called()


@override_settings(**SANDBOX)
class AsaasCustomerConcurrencyTests(TransactionTestCase):
    client_class = APIClient
    setUp = setup_patient

    @skipUnlessDBFeature('has_select_for_update')
    @patch('apps.patients.asaas_customers.AsaasSandboxClient')
    def test_parallel_requests_send_one_customer_post_outside_locks(self, mock):
        from .asaas_customers import ensure_customer
        started, release = Event(), Event()
        client = mock.return_value
        client.find_customers.return_value = {'data': [], 'totalCount': 0, 'hasMore': False}

        def create(**kwargs):
            started.set()
            if not release.wait(timeout=10):
                raise AssertionError('Customer POST held a database lock.')
            return customer_data(kwargs['reference'])

        client.create_customer.side_effect = create

        def run():
            close_old_connections()
            try:
                ensure_customer(self.patient, CPF)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=1) as pool:
            first = pool.submit(run)
            try:
                self.assertTrue(started.wait(timeout=10))
                self.assertEqual(self.client.post(URL, {'cpf': CPF}).status_code, 409)
            finally:
                release.set()
            first.result(timeout=10)
        self.assertEqual(AsaasSandboxCustomer.objects.get().status, 'ready')
        client.create_customer.assert_called_once()
