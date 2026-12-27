import json
import re
import uuid
from secrets import compare_digest

from django.conf import settings
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework.exceptions import ParseError, PermissionDenied
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import asaas_payments
from .asaas import IDENTIFIER, require_sandbox, unavailable
from .models import AsaasSandboxEvent, AsaasSandboxPayment

# ID de evento é opaco e pode conter '&'. Não é usado em URL do provedor;
# preservar integralmente para deduplicação, sem relaxar IDs de cobrança/cliente.
EVENT_IDENTIFIER = re.compile(r"[A-Za-z0-9_&-]{1,128}\Z")


@method_decorator(never_cache, name="dispatch")
class AsaasSandboxWebhookView(APIView):
    # Autenticação exclusiva do provedor; cookies/sessões nunca autorizam este endpoint.
    authentication_classes = []
    permission_classes = [AllowAny]
    http_method_names = ["post", "options"]

    def post(self, request):
        require_sandbox()
        token = settings.ASAAS_SANDBOX_WEBHOOK_TOKEN
        if (not 32 <= len(token) <= 128 or not token.isascii()
                or token == settings.ASAAS_SANDBOX_API_KEY):
            raise unavailable("webhook", "not_configured")
        supplied = request.headers.get("asaas-access-token", "")
        if not supplied.isascii() or not compare_digest(supplied, token):
            raise PermissionDenied("Notificação não autorizada.")
        if request.content_type != "application/json" or len(request.body) > 131_072:
            raise ParseError("Notificação inválida.")
        try:
            data = json.loads(request.body)
            event_id, event = data["id"], data["event"]
            payment = data["payment"]
            payment_id = payment["id"]
            if (not isinstance(event_id, str) or not EVENT_IDENTIFIER.fullmatch(event_id)
                    or not isinstance(event, str) or not event.startswith("PAYMENT_")
                    or len(event) > 80 or not isinstance(payment_id, str)
                    or not IDENTIFIER.fullmatch(payment_id)):
                raise ValueError
        except (ValueError, TypeError, KeyError, RecursionError):
            raise ParseError("Notificação inválida.") from None
        reference = payment.get("externalReference")
        # Referência é apenas localização: valor/status/cliente serão relidos server-side.
        scope = Q(payment_id=payment_id)
        if isinstance(reference, str):
            try:
                reference = uuid.UUID(reference)
            except ValueError:
                pass
            else:
                scope |= Q(payment_id__isnull=True, consultation__checkout_reference=reference)
        order = AsaasSandboxPayment.objects.filter(scope).select_related("consultation").first()
        if order is None:
            return Response({"received": True})
        previous = AsaasSandboxEvent.objects.filter(event_id=event_id).first()
        if previous:
            if previous.payment_id != order.pk:
                raise ParseError("Notificação divergente.")
            return Response({"received": True})
        # Falha externa responde 5xx/409, sem marcar como processado, permitindo reentrega.
        asaas_payments.verify_payment(order.consultation, allow_pending=True,
                                     expected_event=event, source='webhook')
        AsaasSandboxEvent.objects.get_or_create(event_id=event_id, defaults={"payment": order})
        return Response({"received": True})
