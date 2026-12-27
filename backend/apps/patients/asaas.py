"""Transporte Asaas sandbox. Nunca envia transferências ou seleciona produção."""

import json
import logging
import re
from datetime import date
from decimal import Decimal
from http.client import HTTPException, HTTPSConnection
from urllib.parse import urlencode

from django.conf import settings
from rest_framework.exceptions import APIException

logger = logging.getLogger(__name__)
IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
SANDBOX_KEY = re.compile(r"\$aact_hmlg_[!-~]+\Z")
MAX_RESPONSE_BYTES = 1_048_576


class AsaasUnavailable(APIException):
    status_code = 503
    default_detail = "Asaas Sandbox indisponível ou não configurado. Nenhum pagamento presumido."


class AsaasRejected(APIException):
    status_code = 409
    default_detail = ("Criação recusada pelo Asaas. Confira o cadastro fictício no Sandbox; "
                      "depois tente preparar o Pix nesta mesma reserva, antes de expirar.")


def unavailable(stage, reason):
    # Categorias internas, nunca chave, identificador, URL, corpo ou exceção do provedor.
    logger.warning("asaas_sandbox stage=%s reason=%s", stage, reason)
    return AsaasUnavailable()


def sandbox_enabled():
    # O modo hospedado é opt-in e nunca depende de habilitar DEBUG na Internet.
    hosted = (
        not settings.DEBUG and settings.NETNEURO_HOMOLOGATION
        and settings.BOOKINGS_ENABLED and not settings.CLINICAL_DRAFTS_ENABLED
        and settings.SESSION_COOKIE_SECURE and settings.CSRF_COOKIE_SECURE
        and settings.SECURE_SSL_REDIRECT
        and settings.SECURE_PROXY_SSL_HEADER == ("HTTP_X_FORWARDED_PROTO", "https")
    )
    key = settings.ASAAS_SANDBOX_API_KEY
    return bool((settings.DEBUG or hosted) and settings.ASAAS_SANDBOX_ENABLED
                and isinstance(key, str) and SANDBOX_KEY.fullmatch(key))


def require_sandbox():
    if not sandbox_enabled():
        raise unavailable("config", "disabled_or_invalid")
    return settings.ASAAS_SANDBOX_API_KEY


def reject_constant(value):
    # NaN/Infinity não são JSON válido nem valores financeiros utilizáveis.
    raise ValueError


class AsaasSandboxClient:
    def __init__(self):
        require_sandbox()

    def _get(self, resource, identifier=None):
        if resource == "balance" and identifier is None:
            path = "/v3/finance/balance"
        elif (resource in ("payments", "transfers") and isinstance(identifier, str)
              and IDENTIFIER.fullmatch(identifier)):
            path = f"/v3/{resource}/{identifier}"
        else:
            raise unavailable("request", "invalid_resource")
        return self._send("GET", path, resource, expected_id=identifier)

    def _send(self, method, path, stage, *, body=None, expected_id=None):
        key = require_sandbox()
        # Mesmo métodos internos não aceitam host, caminho ou operação arbitrária.
        readable = re.fullmatch(
            r"/v3/(finance/balance|transfers/[A-Za-z0-9_-]{1,128}"
            r"|payments/[A-Za-z0-9_-]{1,128}(/pixQrCode)?"
            r"|(payments|customers)\?externalReference=[A-Za-z0-9_-]{1,128}&limit=2)", path,
        )
        if not ((method == "GET" and readable and body is None)
                or (method == "POST" and path in ("/v3/payments", "/v3/customers")
                    and isinstance(body, bytes))):
            raise unavailable("request", "invalid_resource")
        connection = HTTPSConnection("api-sandbox.asaas.com", timeout=12)
        try:
            headers = {
                "access_token": key,
                "User-Agent": "NetNeuro-Sandbox/1.0",
                "Accept": "application/json",
                "Content-Type": "application/json",
            }
            # HTTPSConnection não segue redirects nem usa proxy de ambiente.
            if body is None:
                connection.request(method, path, headers=headers)
            else:
                connection.request(method, path, body=body, headers=headers)
            response = connection.getresponse()
            if method == "POST" and response.status == 400:
                payload = response.read(MAX_RESPONSE_BYTES + 1)
                if len(payload) <= MAX_RESPONSE_BYTES:
                    data = json.loads(payload)
                    errors = data.get("errors") if isinstance(data, dict) else None
                    if (isinstance(errors, list) and errors
                            and all(isinstance(item, dict) and item.get("code") == "invalid_object"
                                    for item in errors)):
                        raise AsaasRejected()
                raise unavailable(stage, "ambiguous_rejection")
            if response.status not in ((200, 201) if method == "POST" else (200,)):
                raise unavailable(stage, f"http_{response.status:d}")
            payload = response.read(MAX_RESPONSE_BYTES + 1)
            if len(payload) > MAX_RESPONSE_BYTES:
                raise ValueError
            data = json.loads(payload, parse_float=Decimal, parse_constant=reject_constant)
            if not isinstance(data, dict):
                raise ValueError
            if expected_id is not None and data.get("id") != expected_id:
                raise ValueError
            return data
        except (HTTPException, OSError):
            raise unavailable(stage, "connection") from None
        except (ValueError, RecursionError):
            raise unavailable(stage, "invalid_response") from None
        finally:
            connection.close()

    def get_balance(self):
        return self._get("balance")

    def get_payment(self, payment_id):
        return self._get("payments", payment_id)

    def get_transfer(self, transfer_id):
        return self._get("transfers", transfer_id)

    def get_pix_qr_code(self, payment_id):
        if not isinstance(payment_id, str) or not IDENTIFIER.fullmatch(payment_id):
            raise unavailable("request", "invalid_resource")
        return self._send("GET", f"/v3/payments/{payment_id}/pixQrCode", "pix_qr")

    def find_payments(self, reference):
        if not isinstance(reference, str) or not IDENTIFIER.fullmatch(reference):
            raise unavailable("request", "invalid_resource")
        query = urlencode({"externalReference": reference, "limit": 2})
        return self._send("GET", "/v3/payments?" + query, "find_payments")

    def find_customers(self, reference):
        if not isinstance(reference, str) or not IDENTIFIER.fullmatch(reference):
            raise unavailable('request', 'invalid_resource')
        query = urlencode({'externalReference': reference, 'limit': 2})
        return self._send('GET', '/v3/customers?' + query, 'find_customers')

    def create_customer(self, *, name, cpf, reference):
        if (not isinstance(name, str) or not 1 <= len(name) <= 150
                or not isinstance(cpf, str) or not re.fullmatch(r'[0-9]{11}', cpf)
                or not isinstance(reference, str) or not IDENTIFIER.fullmatch(reference)):
            raise unavailable('request', 'invalid_resource')
        # Sem telefone/e-mail, dados clínicos ou identificação da profissional.
        body = json.dumps({'name': name, 'cpfCnpj': cpf, 'externalReference': reference,
                           'notificationDisabled': True}).encode()
        return self._send('POST', '/v3/customers', 'create_customer', body=body)

    def create_pix_payment(self, *, customer_id, reference, amount_cents, due_date):
        if (not isinstance(customer_id, str) or not IDENTIFIER.fullmatch(customer_id)
                or not isinstance(reference, str) or not IDENTIFIER.fullmatch(reference)
                or type(amount_cents) is not int or not 0 < amount_cents <= 2_147_483_647
                or type(due_date) is not date):
            raise unavailable("request", "invalid_resource")
        data = {"customer": customer_id, "billingType": "PIX", "externalReference": reference,
                "dueDate": due_date.isoformat()}
        # Número JSON em reais com centavos exatos; não usar float ou Decimal->float.
        amount = f"{amount_cents // 100}.{amount_cents % 100:02d}"
        body = (json.dumps(data)[:-1] + f', "value": {amount}}}').encode()
        return self._send("POST", "/v3/payments", "create_payment", body=body)
