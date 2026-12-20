"""PayPal REST Orders v2, exclusivamente sandbox. Não há seleção de ambiente Live."""

import base64
import json
import logging
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from . import bookings
from .care_views import Conflict
from .models import AsaasSandboxPayment, Consultation, PayPalSandboxOrder

API_ORIGIN = "https://api-m.sandbox.paypal.com"
logger = logging.getLogger(__name__)
IDENTIFIER = re.compile(r"[A-Za-z0-9-]{1,64}\Z")


class PayPalUnavailable(APIException):
    status_code = 503
    default_detail = "PayPal Sandbox indisponível ou não configurado. Nenhuma aprovação presumida."


def unavailable(stage, reason):
    # Somente categorias internas e status numérico; nunca URL, corpo ou exceção.
    logger.warning("paypal_sandbox stage=%s reason=%s", stage, reason)
    return PayPalUnavailable()


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Nunca encaminhar Authorization a um destino controlado por redirecionamento.
        return None


def configured():
    return bool(settings.PAYPAL_SANDBOX_CLIENT_ID and settings.PAYPAL_SANDBOX_CLIENT_SECRET
                and settings.PAYPAL_SANDBOX_MERCHANT_ID and settings.PAYPAL_SANDBOX_RETURN_ORIGIN)


def return_origin():
    origin = settings.PAYPAL_SANDBOX_RETURN_ORIGIN
    try:
        parsed = urlsplit(origin)
        local = parsed.hostname in ("localhost", "127.0.0.1")
        if (parsed.username or parsed.password or parsed.query or parsed.fragment
                or parsed.path not in ("", "/") or not parsed.netloc
                or not (parsed.scheme == "https" or parsed.scheme == "http" and local)):
            raise ValueError
        _ = parsed.port
    except ValueError:
        raise unavailable("config", "return_origin") from None
    return origin.rstrip("/")


class PayPalClient:
    def __init__(self):
        if not configured():
            raise unavailable("config", "incomplete")
        self.token = None

    def _send(self, method, path, body, headers):
        if not path.startswith("/v") or path.startswith("//"):
            raise PayPalUnavailable()
        stage = {
            "/v1/oauth2/token": "oauth",
            "/v2/checkout/orders": "create_order",
            "/v1/notifications/verify-webhook-signature": "verify_signature",
        }.get(path, "capture" if path.endswith("/capture") else "get_order")
        try:
            request = Request(API_ORIGIN + path, data=body, headers=headers, method=method)
            with build_opener(NoRedirect()).open(request, timeout=12) as response:
                payload = response.read(1_048_577)
                if len(payload) > 1_048_576:
                    raise ValueError
                data = json.loads(payload)
                if not isinstance(data, dict):
                    raise ValueError
                return data
        except HTTPError as exc:
            exc.close()
            raise unavailable(stage, f"http_{exc.code:d}") from None
        except (URLError, TimeoutError, OSError):
            raise unavailable(stage, "connection") from None
        except ValueError:
            raise unavailable(stage, "invalid_response") from None

    def request(self, method, path, *, data=None, request_id=None, raw=None):
        if self.token is None:
            credentials = base64.b64encode(
                f"{settings.PAYPAL_SANDBOX_CLIENT_ID}:{settings.PAYPAL_SANDBOX_CLIENT_SECRET}"
                .encode(),
            ).decode()
            token = self._send("POST", "/v1/oauth2/token", b"grant_type=client_credentials", {
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/x-www-form-urlencoded",
            }).get("access_token")
            if not isinstance(token, str) or not token:
                raise unavailable("oauth", "missing_token")
            self.token = token
        headers = {"Authorization": f"Bearer {self.token}", "Content-Type": "application/json",
                   "Prefer": "return=representation"}
        if request_id:
            headers["PayPal-Request-Id"] = str(request_id)
        return self._send(method, path, raw if raw is not None else (
            json.dumps(data).encode() if data is not None else None), headers)


def validate_order(data, row, order_id):
    try:
        units = data["purchase_units"]
        unit = units[0]
        valid = (data["id"] == order_id and data["intent"] == "CAPTURE" and len(units) == 1
                 and unit["custom_id"] == str(row.checkout_reference)
                 and unit["payee"]["merchant_id"] == settings.PAYPAL_SANDBOX_MERCHANT_ID
                 and unit["amount"]["currency_code"] == row.currency
                 and Decimal(unit["amount"]["value"]) == Decimal(row.amount_cents) / 100)
    except (KeyError, IndexError, TypeError, InvalidOperation):
        valid = False
    if not valid:
        raise Conflict("Pedido PayPal incompatível. Não há confirmação; requer conciliação.")
    return unit


def checkout(row):
    client = PayPalClient()
    origin = return_origin()
    # Mesmo lock usado por cancelamento e agendamento. Rede fora da transação.
    with transaction.atomic():
        current, patient, profile, link = bookings.lock_consultation(row)
        if current.status != "reserved" or current.expires_at <= timezone.now():
            raise Conflict("A reserva expirou ou não está aguardando pagamento.")
        bookings.require_eligible(patient, profile, link)
        if AsaasSandboxPayment.objects.filter(consultation=current).exists():
            raise Conflict("Reserva com Pix iniciado. Verifique esse pagamento antes de mudar.")
        order, _ = PayPalSandboxOrder.objects.get_or_create(consultation=current)
    if order.order_id:
        data = client.request("GET", f"/v2/checkout/orders/{order.order_id}")
    else:
        target = origin + "/conta/consultas?" + urlencode({"paypal_consultation": row.pk})
        data = client.request("POST", "/v2/checkout/orders", request_id=row.checkout_reference,
                              data={
            "intent": "CAPTURE",
            "purchase_units": [{
                "custom_id": str(row.checkout_reference),
                "amount": {"currency_code": row.currency,
                           "value": f"{Decimal(row.amount_cents) / 100:.2f}"},
                "payee": {"merchant_id": settings.PAYPAL_SANDBOX_MERCHANT_ID},
            }],
            "payment_source": {"paypal": {"experience_context": {
                "return_url": target, "cancel_url": target + "&paypal_cancelled=1",
                "shipping_preference": "NO_SHIPPING", "user_action": "PAY_NOW",
            }}},
        })
        order_id = data.get("id")
        if not isinstance(order_id, str) or not IDENTIFIER.fullmatch(order_id):
            raise unavailable("create_order", "invalid_id")
        validate_order(data, row, order_id)
        with transaction.atomic():
            stored = PayPalSandboxOrder.objects.select_for_update().get(pk=order.pk)
            if stored.order_id and stored.order_id != order_id:
                raise Conflict("Pedido divergente; requer conciliação.")
            stored.order_id = order_id
            stored.save(update_fields=["order_id"])
        order.order_id = order_id
    validate_order(data, row, order.order_id)
    for link in data.get("links", []):
        if link.get("rel") in ("approve", "payer-action"):
            url = link.get("href", "")
            # Apenas o checkout hospedado de sandbox, nunca URL arbitrária/Live.
            parsed = urlsplit(url)
            if (parsed.scheme == "https" and parsed.netloc == "www.sandbox.paypal.com"
                    and parsed.path == "/checkoutnow" and not parsed.fragment):
                current = Consultation.objects.get(pk=row.pk)
                if current.status != "reserved" or current.expires_at <= timezone.now():
                    raise Conflict("A reserva mudou. Não prossiga com o pagamento.")
                return {"approval_url": url, "environment": "sandbox"}
    raise Conflict("Pedido sem aprovação disponível. Use Verificar pagamento.")


def verify_payment(row, *, allow_capture=True):
    order = PayPalSandboxOrder.objects.filter(consultation=row).first()
    if not order or not order.order_id:
        raise Conflict("Nenhum pedido PayPal iniciado para esta reserva.")
    client = PayPalClient()
    path = f"/v2/checkout/orders/{order.order_id}"
    data = client.request("GET", path)
    validate_order(data, row, order.order_id)
    if data.get("status") == "APPROVED" and allow_capture:
        with transaction.atomic():
            current, patient, profile, link = bookings.lock_consultation(row)
            if current.status != "reserved" or current.expires_at <= timezone.now():
                raise Conflict("Reserva expirada/cancelada: pagamento não será capturado.")
            bookings.require_eligible(patient, profile, link)
        client.request("POST", path + "/capture", data={}, request_id=order.capture_key)
        # A resposta ao navegador e o retorno do checkout não são prova de pagamento.
        data = client.request("GET", path)
    unit = validate_order(data, row, order.order_id)
    if data.get("status") != "COMPLETED":
        raise Conflict("Pagamento ainda não concluído no PayPal Sandbox. "
                       "Tente verificar novamente.")
    try:
        captures = unit["payments"]["captures"]
        capture = captures[0]
        currency = capture["amount"]["currency_code"]
        paid_at = datetime.fromisoformat(capture["create_time"].replace("Z", "+00:00"))
        amount = Decimal(capture["amount"]["value"]) * 100
        if (len(captures) != 1 or capture["status"] != "COMPLETED"
                or not IDENTIFIER.fullmatch(capture["id"]) or not timezone.is_aware(paid_at)
                or not amount.is_finite() or amount < 0 or amount != amount.to_integral_value()
                or amount > 2_147_483_647 or not isinstance(currency, str)
                or not re.fullmatch(r"[A-Z]{3}", currency)):
            raise ValueError
    except (KeyError, IndexError, TypeError, ValueError, InvalidOperation):
        raise Conflict("Recebimento incompatível. Não há confirmação; "
                       "requer conciliação.") from None
    bookings.apply_verified_payment(
        checkout_reference=row.checkout_reference, provider="paypal-sandbox",
        payment_id=capture["id"], amount_cents=int(amount),
        currency=currency, paid_at=paid_at,
    )
    row.refresh_from_db()
    return row
