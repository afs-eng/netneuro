import json
from datetime import date
from decimal import Decimal
from http.client import HTTPException
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from .asaas import AsaasRejected, AsaasSandboxClient, AsaasUnavailable


@override_settings(DEBUG=True, ASAAS_SANDBOX_ENABLED=True,
                   ASAAS_SANDBOX_API_KEY="$aact_hmlg_synthetic-key")
@patch("apps.patients.asaas.HTTPSConnection")
class AsaasSandboxClientTests(SimpleTestCase):
    def test_customer_creation_sends_minimum_fields_and_disables_notifications(self, connection):
        self.response(connection, {'id': 'cus_individual'}, status=201)
        AsaasSandboxClient().create_customer(name='Pessoa Fictícia', cpf='52998224725',
                                              reference='synthetic-reference')
        call = connection.return_value.request.call_args
        self.assertEqual(call.args, ('POST', '/v3/customers'))
        self.assertEqual(json.loads(call.kwargs['body']), {
            'name': 'Pessoa Fictícia', 'cpfCnpj': '52998224725',
            'externalReference': 'synthetic-reference', 'notificationDisabled': True,
        })
        connection.assert_called_once_with('api-sandbox.asaas.com', timeout=12)

    def test_customer_search_only_accepts_opaque_reference(self, connection):
        self.response(connection, {'data': [], 'totalCount': 0, 'hasMore': False})
        client = AsaasSandboxClient()
        client.find_customers('synthetic-reference')
        self.assertEqual(connection.return_value.request.call_args.args,
                         ('GET', '/v3/customers?externalReference=synthetic-reference&limit=2'))
        connection.reset_mock()
        for reference in ('../customers', 'x?cpfCnpj=123', 'https://example.invalid', None):
            with self.assertRaises(AsaasUnavailable):
                client.find_customers(reference)
        connection.assert_not_called()

    def test_only_structured_validation_rejection_allows_retry(self, connection):
        kwargs = dict(customer_id="cus_synthetic", reference="synthetic-reference",
                      amount_cents=10000, due_date=date(2026, 12, 20))
        self.response(connection, {"errors": [{"code": "invalid_object",
                                             "description": "sensitive-details"}]}, status=400)
        with self.assertRaises(AsaasRejected) as caught:
            AsaasSandboxClient().create_pix_payment(**kwargs)
        self.assertNotIn("sensitive", str(caught.exception))
        for body, status in (({}, 400), ({"errors": []}, 400),
                             ({"errors": [{"code": "unknown"}]}, 400),
                             ({"errors": [{"code": "invalid_object"}]}, 500)):
            self.response(connection, body, status=status)
            with self.assertRaises(AsaasUnavailable):
                AsaasSandboxClient().create_pix_payment(**kwargs)

    def response(self, connection, data, status=200):
        response = connection.return_value.getresponse.return_value
        response.status = status
        response.read.return_value = json.dumps(data).encode()
        return response

    def test_balance_uses_fixed_sandbox_host_timeout_and_headers(self, connection):
        self.response(connection, {"balance": 840.25})
        data = AsaasSandboxClient().get_balance()
        self.assertEqual(data, {"balance": Decimal("840.25")})
        self.assertIsInstance(data["balance"], Decimal)
        connection.assert_called_once_with("api-sandbox.asaas.com", timeout=12)
        connection.return_value.request.assert_called_once_with(
            "GET", "/v3/finance/balance", headers={
                "access_token": "$aact_hmlg_synthetic-key",
                "User-Agent": "NetNeuro-Sandbox/1.0",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
        )
        connection.return_value.close.assert_called_once_with()

    def test_payment_and_transfer_read_only_queries(self, connection):
        client = AsaasSandboxClient()
        for method, identifier, path in (
            (client.get_payment, "pay_synthetic1", "/v3/payments/pay_synthetic1"),
            (client.get_transfer, "synthetic-transfer-1", "/v3/transfers/synthetic-transfer-1"),
        ):
            with self.subTest(path=path):
                self.response(connection, {"id": identifier, "status": "PENDING", "value": 40})
                self.assertEqual(method(identifier)["id"], identifier)
                call = connection.return_value.request.call_args
                self.assertEqual(call.args, ("GET", path))
                self.assertNotIn("body", call.kwargs)
        self.assertEqual(connection.return_value.close.call_count, 2)

    def test_disabled_missing_live_or_malformed_key_never_connects(self, connection):
        for config in (
            {"ASAAS_SANDBOX_ENABLED": False}, {"DEBUG": False},
            {"ASAAS_SANDBOX_API_KEY": ""},
            {"ASAAS_SANDBOX_API_KEY": "$aact_prod_synthetic-key"},
            {"ASAAS_SANDBOX_API_KEY": "$aact_hmlg_"},
            {"ASAAS_SANDBOX_API_KEY": "$aact_hmlg_synthetic\r\nheader"},
            {"ASAAS_SANDBOX_API_KEY": "$aact_hmlg_synthetic key"},
        ):
            with self.subTest(config=list(config)), override_settings(**config):
                with self.assertLogs("apps.patients.asaas", level="WARNING"), \
                        self.assertRaises(AsaasUnavailable):
                    AsaasSandboxClient().get_balance()
        connection.assert_not_called()

    def test_arbitrary_identifiers_cannot_change_destination_or_query(self, connection):
        client = AsaasSandboxClient()
        for identifier in (
            "", "../finance/balance", "https://example.invalid", "//example.invalid",
            "pay_1?other=1", "pay_1#fragment", "pay_1/extra", "pay_%2f", "pay_\n1",
            "pay_ 1", "x" * 129, None, 123,
        ):
            for method in (client.get_payment, client.get_transfer):
                with self.subTest(identifier=repr(identifier), method=method.__name__):
                    with self.assertLogs("apps.patients.asaas", level="WARNING"), \
                            self.assertRaises(AsaasUnavailable):
                        method(identifier)
        connection.assert_not_called()

    def test_response_for_another_object_is_rejected(self, connection):
        self.response(connection, {"id": "other", "status": "RECEIVED", "value": 100})
        for method in (AsaasSandboxClient().get_payment, AsaasSandboxClient().get_transfer):
            with (self.subTest(method=method.__name__),
                  self.assertLogs("apps.patients.asaas", level="WARNING"),
                  self.assertRaises(AsaasUnavailable)):
                method("synthetic1")

    def test_transport_rejects_unlisted_resources_before_network(self, connection):
        client = AsaasSandboxClient()
        for resource, identifier in (
            ("https://api.asaas.com/v3/transfers", None), ("customers", "synthetic1"),
            ("balance", "synthetic1"), ("transfers", None),
        ):
            with (self.subTest(resource=resource),
                  self.assertLogs("apps.patients.asaas", level="WARNING"),
                  self.assertRaises(AsaasUnavailable)):
                client._get(resource, identifier)
        connection.assert_not_called()

    def test_decimal_values_do_not_round_through_binary_float(self, connection):
        response = self.response(connection, {})
        response.read.return_value = b'{"balance": 9007199254740991.99}'
        self.assertEqual(AsaasSandboxClient().get_balance()["balance"],
                         Decimal("9007199254740991.99"))

    def test_response_transport_failure_is_sanitized(self, connection):
        connection.return_value.getresponse.side_effect = HTTPException("sensitive-pix")
        with self.assertLogs("apps.patients.asaas", level="WARNING") as logs:
            with self.assertRaises(AsaasUnavailable) as caught:
                AsaasSandboxClient().get_transfer("synthetic-transfer-1")
        self.assertNotIn("sensitive", str(caught.exception))
        self.assertEqual(logs.records[0].getMessage(),
                         "asaas_sandbox stage=transfers reason=connection")
        connection.return_value.close.assert_called_once_with()

    def test_redirect_and_http_errors_are_not_followed_or_exposed(self, connection):
        statuses = (301, 302, 307, 308, 400, 401, 403, 404, 429, 500, 503)
        for status in statuses:
            with self.subTest(status=status):
                response = self.response(connection, {"errors": ["sensitive"]}, status=status)
                response.read.reset_mock()
                with self.assertLogs("apps.patients.asaas", level="WARNING") as logs:
                    with self.assertRaises(AsaasUnavailable) as caught:
                        AsaasSandboxClient().get_balance()
                self.assertEqual([record.getMessage() for record in logs.records],
                                 [f"asaas_sandbox stage=balance reason=http_{status}"])
                self.assertNotIn("sensitive", str(caught.exception))
                response.read.assert_not_called()
        self.assertEqual(connection.call_count, len(statuses))
        self.assertEqual(connection.return_value.request.call_count, len(statuses))
        self.assertEqual(connection.return_value.close.call_count, len(statuses))

    def test_invalid_or_oversized_responses_are_bounded_and_redacted(self, connection):
        response = self.response(connection, {})
        for body in (b"[]", b"null", b'"sensitive"', b"invalid sensitive JSON", b"\xff",
                     b'{"balance": NaN}', b'{"balance": Infinity}',
                     b"x" * 1_048_577, b"[" * 1500):
            with self.subTest(body_length=len(body)):
                response.read.return_value = body
                with self.assertLogs("apps.patients.asaas", level="WARNING") as logs:
                    with self.assertRaises(AsaasUnavailable) as caught:
                        AsaasSandboxClient().get_balance()
                response.read.assert_called_with(1_048_577)
                self.assertNotIn("sensitive", str(caught.exception))
                self.assertEqual(logs.records[0].getMessage(),
                                 "asaas_sandbox stage=balance reason=invalid_response")
        self.assertEqual(connection.return_value.close.call_count, 9)

    def test_network_errors_close_connection_and_do_not_retry_or_expose_data(self, connection):
        for failure in (TimeoutError, OSError, HTTPException):
            with self.subTest(failure=failure.__name__):
                connection.return_value.request.reset_mock()
                connection.return_value.request.side_effect = failure("sensitive-token-pix")
                with self.assertLogs("apps.patients.asaas", level="WARNING") as logs:
                    with self.assertRaises(AsaasUnavailable) as caught:
                        AsaasSandboxClient().get_balance()
                self.assertNotIn("sensitive", str(caught.exception))
                self.assertEqual(logs.records[0].getMessage(),
                                 "asaas_sandbox stage=balance reason=connection")
                self.assertEqual(connection.return_value.request.call_count, 1)
        self.assertEqual(connection.return_value.close.call_count, 3)

    def test_existing_client_cannot_be_used_after_disabling_sandbox(self, connection):
        client = AsaasSandboxClient()
        for config in ({"ASAAS_SANDBOX_ENABLED": False}, {"DEBUG": False},
                       {"ASAAS_SANDBOX_API_KEY": "$aact_prod_synthetic-key"}):
            with self.subTest(config=list(config)), override_settings(**config):
                with self.assertLogs("apps.patients.asaas", level="WARNING"), \
                        self.assertRaises(AsaasUnavailable):
                    client.get_balance()
        connection.assert_not_called()

    def test_hosted_sandbox_uses_fixed_host_without_debug_and_rechecks_guards(self, connection):
        hosted = dict(DEBUG=False, NETNEURO_HOMOLOGATION=True, BOOKINGS_ENABLED=True,
                      CLINICAL_DRAFTS_ENABLED=False, SESSION_COOKIE_SECURE=True,
                      CSRF_COOKIE_SECURE=True, SECURE_SSL_REDIRECT=True,
                      SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"))
        with override_settings(**hosted):
            self.response(connection, {"balance": 0})
            client = AsaasSandboxClient()
            self.assertEqual(client.get_balance(), {"balance": 0})
            connection.assert_called_once_with("api-sandbox.asaas.com", timeout=12)
            connection.reset_mock()
            for config in ({"NETNEURO_HOMOLOGATION": False}, {"BOOKINGS_ENABLED": False},
                           {"SESSION_COOKIE_SECURE": False}, {"CSRF_COOKIE_SECURE": False},
                           {"SECURE_SSL_REDIRECT": False}, {"SECURE_PROXY_SSL_HEADER": None},
                           {"CLINICAL_DRAFTS_ENABLED": True},
                           {"ASAAS_SANDBOX_API_KEY": "$aact_prod_synthetic"}):
                with (self.subTest(config=list(config)), override_settings(**config),
                      self.assertLogs("apps.patients.asaas", level="WARNING"),
                      self.assertRaises(AsaasUnavailable)):
                    client.get_balance()
            connection.assert_not_called()

    def test_create_pix_uses_exact_cents_and_only_allowed_post(self, connection):
        self.response(connection, {"id": "pay_synthetic1"}, status=201)
        AsaasSandboxClient().create_pix_payment(
            customer_id="cus_synthetic", reference="synthetic-reference", amount_cents=10001,
            due_date=date(2026, 12, 20),
        )
        call = connection.return_value.request.call_args
        self.assertEqual(call.args, ("POST", "/v3/payments"))
        data = json.loads(call.kwargs["body"], parse_float=Decimal)
        self.assertEqual(data, {"customer": "cus_synthetic", "billingType": "PIX",
                               "externalReference": "synthetic-reference",
                               "value": Decimal("100.01"),
                               "dueDate": "2026-12-20"})
        connection.assert_called_once_with("api-sandbox.asaas.com", timeout=12)

    def test_qr_and_recovery_use_only_narrow_get_endpoints(self, connection):
        self.response(connection, {"payload": "SYNTHETIC"})
        client = AsaasSandboxClient()
        client.get_pix_qr_code("pay_synthetic1")
        self.assertEqual(connection.return_value.request.call_args.args,
                         ("GET", "/v3/payments/pay_synthetic1/pixQrCode"))
        self.response(connection, {"data": [], "totalCount": 0, "hasMore": False})
        client.find_payments("synthetic-reference")
        self.assertEqual(connection.return_value.request.call_args.args,
                         ("GET", "/v3/payments?externalReference=synthetic-reference&limit=2"))

    def test_create_validation_and_transfer_mutations_never_open_connection(self, connection):
        client = AsaasSandboxClient()
        for changed in ({"amount_cents": True}, {"amount_cents": 1.5}, {"amount_cents": 0},
                        {"reference": "../other"}, {"customer_id": "cus?other"},
                        {"due_date": "2026-12-20"}):
            data = {"customer_id": "cus_synthetic", "reference": "synthetic-reference",
                    "amount_cents": 10000, "due_date": date(2026, 12, 20), **changed}
            with (self.subTest(field=list(changed)),
                  self.assertLogs("apps.patients.asaas", level="WARNING"),
                  self.assertRaises(AsaasUnavailable)):
                client.create_pix_payment(**data)
        for method, path, body in (("POST", "/v3/transfers", b"{}"),
                                   ("DELETE", "/v3/payments/pay_synthetic1", None),
                                   ("GET", "https://api.asaas.com/v3/payments", None)):
            with (self.subTest(method=method),
                  self.assertLogs("apps.patients.asaas", level="WARNING"),
                  self.assertRaises(AsaasUnavailable)):
                client._send(method, path, "test", body=body)
        connection.assert_not_called()
