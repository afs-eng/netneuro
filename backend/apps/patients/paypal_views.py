import json

from django.conf import settings
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework.exceptions import ParseError, PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import PayPalSandboxOrder
from .paypal import IDENTIFIER, PayPalClient, PayPalUnavailable, verify_payment


@method_decorator(never_cache, name="dispatch")
class PayPalSandboxWebhookView(APIView):
    # Autenticado pela assinatura PayPal, não por sessão/cookie do navegador.
    authentication_classes = []
    permission_classes = [AllowAny]
    http_method_names = ["post", "options"]

    def post(self, request):
        if not settings.BOOKINGS_ENABLED or not settings.PAYPAL_SANDBOX_WEBHOOK_ID:
            raise PayPalUnavailable()
        body = request.body
        if len(body) > 131_072 or request.content_type != "application/json":
            raise ParseError("Notificação inválida.")
        try:
            event = json.loads(body)
            if not isinstance(event, dict):
                raise ValueError
        except (ValueError, UnicodeError):
            raise ParseError("Notificação inválida.") from None
        fields = {}
        for key in ("transmission_id", "transmission_time", "cert_url", "auth_algo",
                    "transmission_sig"):
            value = request.headers.get("PAYPAL-" + key.replace("_", "-"), "")
            if not value or len(value) > 4096:
                raise PermissionDenied("Assinatura ausente ou inválida.")
            fields[key] = value
        fields["webhook_id"] = settings.PAYPAL_SANDBOX_WEBHOOK_ID
        # Preserva os bytes do evento; não busca cert_url nem links do corpo recebido.
        raw = json.dumps(fields).encode()[:-1] + b', "webhook_event":' + body + b"}"
        verified = PayPalClient().request(
            "POST", "/v1/notifications/verify-webhook-signature", raw=raw,
        )
        if verified.get("verification_status") != "SUCCESS":
            raise PermissionDenied("Assinatura ausente ou inválida.")
        event_type = event.get("event_type")
        if event_type not in ("CHECKOUT.ORDER.APPROVED", "PAYMENT.CAPTURE.COMPLETED"):
            return Response({"status": "ignored"})
        try:
            resource = event["resource"]
            order_id = (resource["id"] if event_type == "CHECKOUT.ORDER.APPROVED"
                        else resource["supplementary_data"]["related_ids"]["order_id"])
            if not isinstance(order_id, str) or not IDENTIFIER.fullmatch(order_id):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            raise ParseError("Notificação inválida.") from None
        order = PayPalSandboxOrder.objects.select_related("consultation").filter(
            order_id=order_id,
        ).first()
        if order is None:
            return Response({"status": "ignored"})
        # Dados financeiros vêm de GET autenticado ao PSP, nunca do evento ou navegador.
        verify_payment(order.consultation, allow_capture=event_type == "CHECKOUT.ORDER.APPROVED")
        return Response({"status": "processed"})
