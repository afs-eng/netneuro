"""Pix sandbox local/homologação, sem transferência ou confirmação pelo navegador."""

from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import APIException

from apps.professionals.availability import BRASILIA

from . import bookings
from .asaas import (
    IDENTIFIER,
    AsaasRejected,
    AsaasSandboxClient,
    require_sandbox,
    sandbox_enabled,
    unavailable,
)
from .care_views import Conflict
from .models import AsaasSandboxCustomer, AsaasSandboxPayment, PayPalSandboxOrder


class UncertainPayment(Conflict):
    """Criação sem resultado único; nunca autoriza repetir o POST."""


CHECK_FAILURES = ('unavailable', 'divergent', 'uncertain')


def available():
    return sandbox_enabled()


def validate_payment(data, row, order, payment_id=None, *, allow_refunds=False):
    try:
        amount = data["value"]
        valid = (
            isinstance(data["id"], str) and IDENTIFIER.fullmatch(data["id"])
            and (payment_id is None or data["id"] == payment_id)
            and data["customer"] == order.customer_id
            and data["externalReference"] == str(row.checkout_reference)
            and data["billingType"] == "PIX" and row.currency == "BRL"
            and type(amount) in (int, Decimal) and Decimal(amount).is_finite()
            and Decimal(amount) * 100 == row.amount_cents
            and data["dueDate"] == order.due_date.isoformat()
            and data.get("deleted", False) is False
            and (allow_refunds or not data.get("refunds")) and not data.get("split")
        )
    except (KeyError, TypeError, InvalidOperation):
        valid = False
    if not valid:
        raise Conflict("Cobrança Pix incompatível. Nenhum pagamento presumido; requer conciliação.")


def recover_payment(client, row, order, *, allow_refunds=False):
    if order.payment_id:
        return order.payment_id
    result = client.find_payments(str(row.checkout_reference))
    matches = result.get("data")
    if (result.get("totalCount") != 1 or result.get("hasMore") is not False
            or not isinstance(matches, list) or len(matches) != 1
            or not isinstance(matches[0], dict)):
        raise UncertainPayment("Criação do Pix ainda incerta ou divergente. Não pague novamente; "
                               "aguarde e tente verificar ou procure o suporte.")
    validate_payment(matches[0], row, order, allow_refunds=allow_refunds)
    store_payment_id(order, matches[0]["id"])
    return order.payment_id


def store_payment_id(order, payment_id):
    with transaction.atomic():
        stored = AsaasSandboxPayment.objects.select_for_update().get(pk=order.pk)
        if stored.payment_id and stored.payment_id != payment_id:
            raise Conflict("Cobranças divergentes. Requer conciliação antes de continuar.")
        stored.payment_id = payment_id
        stored.save(update_fields=["payment_id"])
    order.payment_id = payment_id


def require_pending(row, patient, profile, link):
    if (row.status != "reserved" or row.expires_at <= timezone.now()
            or row.payment_status != "not_configured" or row.needs_review):
        raise Conflict("Reserva expirada ou alterada. Confira as consultas antes de pagar.")
    bookings.require_eligible(patient, profile, link)
    if not patient.cpf_digest or not patient.phone:
        raise Conflict("Complete os dados do paciente antes de preparar o pagamento.")


def checkout(row):
    require_sandbox()
    # Claim durável: apenas quem cria a intenção pode enviar um único POST ao Asaas.
    # Repetições recuperam por referência, nunca supõem que ausência/timeout permite repostar.
    with transaction.atomic():
        current, patient, profile, link = bookings.lock_consultation(row)
        require_pending(current, patient, profile, link)
        if PayPalSandboxOrder.objects.filter(consultation=current).exists():
            raise Conflict("Reserva com PayPal iniciado. Verifique esse pagamento antes de mudar.")
        order = AsaasSandboxPayment.objects.filter(consultation=current).first()
        created = order is None
        if created:
            # Nunca usar cliente compartilhado em cobranças novas. As antigas mantêm
            # seu snapshot customer_id e continuam verificáveis pelo fluxo anterior.
            binding = AsaasSandboxCustomer.objects.filter(patient=patient, status='ready').first()
            if binding is None:
                raise Conflict('Regularize seu vínculo Pix em Meus dados antes de preparar '
                               'uma nova cobrança. Não é necessário criar outra conta.')
            order = AsaasSandboxPayment.objects.create(
                consultation=current, customer_id=binding.customer_id,
                due_date=timezone.localdate(timezone=BRASILIA),
            )
    client = AsaasSandboxClient()
    if not created and order.creation_rejected:
        # Só uma rejeição explícita e estruturada autoriza nova tentativa. Nunca timeout.
        result = client.find_payments(str(row.checkout_reference))
        if (result.get("totalCount") == 0 and result.get("hasMore") is False
                and result.get("data") == []):
            with transaction.atomic():
                current, patient, profile, link = bookings.lock_consultation(row)
                require_pending(current, patient, profile, link)
                stored = AsaasSandboxPayment.objects.select_for_update().get(pk=order.pk)
                if stored.creation_rejected and not stored.payment_id:
                    stored.creation_rejected = False
                    stored.save(update_fields=["creation_rejected"])
                    created = True
    if created:
        try:
            data = client.create_pix_payment(
                customer_id=order.customer_id, reference=str(row.checkout_reference),
                amount_cents=row.amount_cents, due_date=order.due_date,
            )
        except AsaasRejected:
            AsaasSandboxPayment.objects.filter(pk=order.pk, payment_id__isnull=True).update(
                creation_rejected=True,
            )
            raise
        validate_payment(data, row, order)
        store_payment_id(order, data["id"])
    payment_id = recover_payment(client, row, order)
    data = client.get_payment(payment_id)
    validate_payment(data, row, order, payment_id)
    if data.get("status") != "PENDING":
        raise Conflict("Cobrança não está pendente. Use Verificar Pix antes de tentar novamente.")
    qr = client.get_pix_qr_code(payment_id)
    payload = qr.get("payload")
    if (not isinstance(payload, str) or not 1 <= len(payload) <= 8192
            or not all(32 <= ord(char) <= 126 for char in payload)):
        raise unavailable("pix_qr", "invalid_response")
    # Rede fora da transação; reconferir o prazo e a autorização antes de entregar o código.
    with transaction.atomic():
        current, patient, profile, link = bookings.lock_consultation(row)
        require_pending(current, patient, profile, link)
    return {"environment": "sandbox", "payment_id": payment_id, "payload": payload,
            "expires_at": current.expires_at.isoformat()}


def verify_payment(row, *, allow_pending=False, expected_event=None, source='manual'):
    require_sandbox()
    if source not in ('manual', 'webhook', 'reconciliation'):
        raise ValueError('Origem de verificação inválida.')
    # Reserva um número antes da rede, em transação curta sem locks assistenciais.
    # Uma tentativa antiga que terminar depois não sobrescreve o resultado da mais nova.
    with transaction.atomic():
        order = AsaasSandboxPayment.objects.select_for_update().filter(consultation=row).first()
        if order is None:
            raise Conflict("Nenhum Pix Asaas iniciado para esta reserva.")
        order.check_attempts += 1
        attempt = order.check_attempts
        order.save(update_fields=['check_attempts'])
    try:
        result, outcome = _verify_payment(row, expected_event=expected_event)
    except APIException as exc:
        outcome = ('uncertain' if isinstance(exc, UncertainPayment)
                   else 'divergent' if isinstance(exc, Conflict) else 'unavailable')
        record_check(order.pk, attempt, outcome, source)
        raise
    record_check(order.pk, attempt, outcome, source)
    result._asaas_check_result = outcome
    if outcome == 'pending' and not allow_pending:
        raise Conflict("Pix ainda não recebido no Asaas Sandbox. Nenhum pagamento presumido.")
    return result


def record_check(order_id, attempt, outcome, source):
    # Apenas categorias internas. Nunca persistir mensagens, corpos ou exceções do PSP.
    AsaasSandboxPayment.objects.filter(pk=order_id, check_attempts=attempt).update(
        last_checked_at=timezone.now(), last_check_result=outcome, last_check_source=source,
    )


def _verify_payment(row, *, expected_event=None):
    require_sandbox()
    order = AsaasSandboxPayment.objects.filter(consultation=row).first()
    if order is None:
        raise Conflict("Nenhum Pix Asaas iniciado para esta reserva.")
    client = AsaasSandboxClient()
    payment_id = recover_payment(client, row, order, allow_refunds=True)
    data = client.get_payment(payment_id)
    validate_payment(data, row, order, payment_id, allow_refunds=True)
    status = data.get("status")
    alert = None
    if status == "REFUNDED":
        alert = "refunded"
    elif data.get("refunds") or status in (
        "REFUND_REQUESTED", "REFUND_IN_PROGRESS", "CHARGEBACK_REQUESTED",
        "CHARGEBACK_DISPUTE", "AWAITING_CHARGEBACK_REVERSAL",
    ):
        alert = "review"
    if ((expected_event == "PAYMENT_RECEIVED" and status != "RECEIVED" and not alert)
            or (expected_event in ("PAYMENT_REFUNDED", "PAYMENT_PARTIALLY_REFUNDED",
                                   "PAYMENT_REFUND_IN_PROGRESS", "PAYMENT_CHARGEBACK_REQUESTED",
                                   "PAYMENT_CHARGEBACK_DISPUTE") and not alert)):
        raise unavailable("webhook", "awaiting_provider_sync")
    with transaction.atomic():
        current, _, _, _ = bookings.lock_consultation(row)
        order = AsaasSandboxPayment.objects.select_for_update().get(pk=order.pk)
        if alert or order.financial_status in ("review", "refunded"):
            target = "refunded" if "refunded" in (alert, order.financial_status) else "review"
            if order.financial_status != target:
                order.financial_status = target
                order.save(update_fields=["financial_status"])
                current.revision += 1
                bookings.event(current, f"asaas_{target}", None)
            current.needs_review = True
            # A confirmação histórica exige pagamento no banco. O alerta financeiro
            # é separado; não apagamos recebimento nem enfraquecemos essa constraint.
            if current.payment_status == "not_configured":
                current.payment_status = "review"
            current.save(update_fields=["needs_review", "payment_status", "revision"])
            row.refresh_from_db()
            return row, target
        if status != "RECEIVED":
            row.refresh_from_db()
            return row, 'pending'
        if order.first_received_at is None:
            # Sandbox não fornece hora bancária no paymentDate. Usar a primeira observação
            # local, conservadora: recebimento observado após expiração entra em análise.
            order.first_received_at = timezone.now()
            order.save(update_fields=["first_received_at"])
        bookings.apply_verified_payment(
            checkout_reference=current.checkout_reference, provider="asaas-sandbox",
            payment_id=payment_id, amount_cents=current.amount_cents, currency=current.currency,
            paid_at=order.first_received_at,
        )
        order.financial_status = "received"
        order.save(update_fields=["financial_status"])
    row.refresh_from_db()
    return row, 'review' if row.needs_review else 'received'
