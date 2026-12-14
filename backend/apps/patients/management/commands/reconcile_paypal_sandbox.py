from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from rest_framework.exceptions import APIException

from apps.patients.models import PayPalSandboxOrder
from apps.patients.paypal import configured, verify_payment


class Command(BaseCommand):
    help = "Concilia pedidos PayPal Sandbox já capturados; não cria nem captura pagamentos."

    def add_arguments(self, parser):
        parser.add_argument("--after-id", type=int, default=0)
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        if not settings.BOOKINGS_ENABLED or not configured():
            raise CommandError("Conciliação sandbox não habilitada/configurada.")
        if not 1 <= options["limit"] <= 1000 or options["after_id"] < 0:
            raise CommandError("Use limit entre 1 e 1000 e after-id não negativo.")
        rows = PayPalSandboxOrder.objects.filter(pk__gt=options["after_id"]).exclude(
            order_id__isnull=True,
        ).select_related("consultation").order_by("pk")[:options["limit"]]
        checked = pending = 0
        last_id = options["after_id"]
        for order in rows:
            last_id = order.pk
            try:
                verify_payment(order.consultation, allow_capture=False)
                checked += 1
            except APIException:
                pending += 1
        # Contagens e cursor técnico, sem dados pessoais, segredos ou resposta PayPal.
        self.stdout.write(f"verificados={checked} pendentes={pending} proximo_after_id={last_id}")
        if pending:
            raise CommandError("Há pedidos pendentes/indisponíveis; revisar antes de repetir.")
