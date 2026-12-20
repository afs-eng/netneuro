"""Transporte Asaas sandbox, somente leitura e sem confirmação financeira local."""

import json
import logging
import re
from decimal import Decimal
from http.client import HTTPException, HTTPSConnection

from django.conf import settings
from rest_framework.exceptions import APIException

logger = logging.getLogger(__name__)
IDENTIFIER = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
SANDBOX_KEY = re.compile(r"\$aact_hmlg_[!-~]+\Z")
MAX_RESPONSE_BYTES = 1_048_576


class AsaasUnavailable(APIException):
    status_code = 503
    default_detail = "Asaas Sandbox indisponível ou não configurado. Nenhum pagamento presumido."


def unavailable(stage, reason):
    # Categorias internas, nunca chave, identificador, URL, corpo ou exceção do provedor.
    logger.warning("asaas_sandbox stage=%s reason=%s", stage, reason)
    return AsaasUnavailable()


def require_sandbox():
    key = settings.ASAAS_SANDBOX_API_KEY
    if (not settings.DEBUG or not settings.ASAAS_SANDBOX_ENABLED
            or not isinstance(key, str) or not SANDBOX_KEY.fullmatch(key)):
        raise unavailable("config", "disabled_or_invalid")
    return key


def reject_constant(value):
    # NaN/Infinity não são JSON válido nem valores financeiros utilizáveis.
    raise ValueError


class AsaasSandboxClient:
    def __init__(self):
        require_sandbox()

    def _get(self, resource, identifier=None):
        key = require_sandbox()
        if resource == "balance" and identifier is None:
            path = "/v3/finance/balance"
        elif (resource in ("payments", "transfers") and isinstance(identifier, str)
              and IDENTIFIER.fullmatch(identifier)):
            path = f"/v3/{resource}/{identifier}"
        else:
            raise unavailable("request", "invalid_resource")
        connection = HTTPSConnection("api-sandbox.asaas.com", timeout=12)
        try:
            # GET sem corpo; HTTPSConnection não segue redirects nem usa proxy de ambiente.
            connection.request("GET", path, headers={
                "access_token": key,
                "User-Agent": "NetNeuro-Sandbox/1.0",
                "Accept": "application/json",
                "Content-Type": "application/json",
            })
            response = connection.getresponse()
            if response.status != 200:
                raise unavailable(resource, f"http_{response.status:d}")
            payload = response.read(MAX_RESPONSE_BYTES + 1)
            if len(payload) > MAX_RESPONSE_BYTES:
                raise ValueError
            data = json.loads(payload, parse_float=Decimal, parse_constant=reject_constant)
            if not isinstance(data, dict):
                raise ValueError
            if identifier is not None and data.get("id") != identifier:
                raise ValueError
            return data
        except (HTTPException, OSError):
            raise unavailable(resource, "connection") from None
        except (ValueError, RecursionError):
            raise unavailable(resource, "invalid_response") from None
        finally:
            connection.close()

    def get_balance(self):
        return self._get("balance")

    def get_payment(self, payment_id):
        return self._get("payments", payment_id)

    def get_transfer(self, transfer_id):
        return self._get("transfers", transfer_id)
