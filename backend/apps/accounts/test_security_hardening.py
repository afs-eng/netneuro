import json
from io import BytesIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase

from config.parsers import MAX_JSON_BYTES, BoundedJSONParser, JSONBodyTooLarge


class LoginIdentityLimitTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.user = get_user_model().objects.create_user(
            username='security-synthetic', email='security@example.invalid',
            password='Synthetic-482!password',
        )

    def attempt(self, identity, index, password='incorrect'):
        client = APIClient(enforce_csrf_checks=True)
        token = client.get(reverse('auth-csrf')).data['csrfToken']
        return client.post(reverse('auth-login'), {**identity, 'password': password},
                           format='json', REMOTE_ADDR=f'192.0.2.{index}',
                           HTTP_X_CSRFTOKEN=token)

    def test_rotating_origins_cannot_reset_email_budget(self):
        for index in range(1, 11):
            email = ' SECURITY@EXAMPLE.INVALID ' if index % 2 else self.user.email
            self.assertEqual(self.attempt({'email': email}, index).status_code, 400)
        with patch('apps.accounts.views.authenticate', return_value=None) as authenticate:
            response = self.attempt({'email': self.user.email}, 11, 'Synthetic-482!password')
        self.assertEqual(response.status_code, 429)
        authenticate.assert_not_called()
        self.assertGreater(int(response['Retry-After']), 0)
        self.assertIn('no-store', response['Cache-Control'])
        self.assertNotIn(self.user.email, str(response.data))

    def test_legacy_username_also_has_a_budget(self):
        for index in range(1, 11):
            self.assertEqual(self.attempt({'username': self.user.username}, index).status_code, 400)
        self.assertEqual(self.attempt({'username': self.user.username}, 11).status_code, 429)

    def test_unknown_email_has_the_same_budget_as_an_existing_account(self):
        identity = {'email': 'absent@example.invalid'}
        for index in range(1, 11):
            self.assertEqual(self.attempt(identity, index).status_code, 400)
        self.assertEqual(self.attempt(identity, 11).status_code, 429)

    def test_other_identity_can_still_log_in_from_another_origin(self):
        for index in range(1, 11):
            self.attempt({'email': 'absent@example.invalid'}, index)
        response = self.attempt({'email': self.user.email}, 11, 'Synthetic-482!password')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.cookies['sessionid']['httponly'])

    def test_identity_budget_expires(self):
        with patch('time.time', return_value=1_800_000_000):
            for index in range(1, 11):
                self.attempt({'email': self.user.email}, index)
            self.assertEqual(self.attempt({'email': self.user.email}, 11).status_code, 429)
        with patch('time.time', return_value=1_800_000_061):
            self.assertEqual(self.attempt({'email': self.user.email}, 12).status_code, 400)

    def test_cache_keys_do_not_contain_credentials(self):
        with patch.object(cache, 'set', wraps=cache.set) as write:
            self.attempt({'email': self.user.email}, 1)
            self.attempt({'username': self.user.username}, 2)
        keys = [call.args[0] for call in write.call_args_list]
        identity_keys = [key for key in keys if key.startswith('throttle_login_identity_')]
        self.assertEqual(len(identity_keys), 2)
        for key in identity_keys:
            self.assertRegex(key, r'^throttle_login_identity_[0-9a-f]{64}$')
        for value in (self.user.email, self.user.username, 'incorrect'):
            self.assertNotIn(value, str(keys))


class JSONInputLimitTests(SimpleTestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = APIClient(enforce_csrf_checks=True)
        self.token = self.client.get(reverse('auth-csrf')).data['csrfToken']

    def post(self, body):
        return self.client.post(reverse('auth-login'), body, content_type='application/json',
                                HTTP_X_CSRFTOKEN=self.token)

    def test_oversized_json_is_rejected_before_deserialization(self):
        # JSON válido cujo padding excede o limite de 512 KiB.
        with patch('apps.accounts.views.authenticate') as authenticate:
            response = self.post(b'{}' + b' ' * (512 * 1024))
        self.assertEqual(response.status_code, 413)
        authenticate.assert_not_called()
        self.assertIn('no-store', response['Cache-Control'])

    def test_exact_limit_and_regular_json_reach_validation(self):
        for body in (b'{}', b'{}' + b' ' * (512 * 1024 - 2)):
            response = self.post(body)
            self.assertEqual(response.status_code, 400)
            self.assertIn('password', response.data)

    def test_malformed_json_does_not_echo_input(self):
        secret = 'synthetic-sensitive-marker'
        response = self.post(json.dumps({'password': secret})[:-1])
        self.assertEqual(response.status_code, 400)
        self.assertNotIn(secret, str(response.data))


class BoundedJSONParserTests(SimpleTestCase):
    def test_stream_without_content_length_is_read_only_up_to_limit_plus_one(self):
        stream = BytesIO(b' ' * (MAX_JSON_BYTES + 100))
        with self.assertRaises(JSONBodyTooLarge):
            BoundedJSONParser().parse(stream)
        self.assertEqual(stream.tell(), MAX_JSON_BYTES + 1)

    def test_limit_counts_bytes_not_unicode_characters(self):
        body = json.dumps({'value': 'ç' * (MAX_JSON_BYTES // 2)}, ensure_ascii=False)
        self.assertLess(len(body), MAX_JSON_BYTES)
        with self.assertRaises(JSONBodyTooLarge):
            BoundedJSONParser().parse(BytesIO(body.encode()))

    def test_maximum_clinical_text_fields_still_fit_as_utf8_json(self):
        # Três campos de 20.000 caracteres, inclusive não BMP, continuam compatíveis.
        data = {field: '😀' * 20000 for field in ('demand', 'objectives', 'content')}
        body = json.dumps(data, ensure_ascii=False).encode()
        self.assertLess(len(body), MAX_JSON_BYTES)
        self.assertEqual(BoundedJSONParser().parse(BytesIO(body)), data)
