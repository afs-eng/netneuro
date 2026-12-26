from django.core.management.base import BaseCommand, CommandError
from rest_framework.exceptions import APIException

from apps.patients.asaas_payments import available, verify_payment
from apps.patients.models import AsaasSandboxPayment


class Command(BaseCommand):
    help = "Concilia Pix Asaas Sandbox existentes; nunca cria cobrança nem transferência."

    def add_arguments(self, parser):
        parser.add_argument("--after-id", type=int, default=0)
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        if not available():
            raise CommandError("Asaas Sandbox não habilitado/configurado.")
        if not 1 <= options["limit"] <= 1000 or options["after_id"] < 0:
            raise CommandError("Use limit entre 1 e 1000 e after-id não negativo.")
        rows = AsaasSandboxPayment.objects.filter(pk__gt=options["after_id"]).select_related(
            "consultation",
        ).order_by("pk")[:options["limit"]]
        checked = failures = last = 0
        for order in rows:
            last = order.pk
            try:
                verify_payment(order.consultation, allow_pending=True)
                checked += 1
            except APIException:
                failures += 1
        self.stdout.write(f"verificados={checked} pendentes_ou_falhas={failures} after_id={last}")
        if failures:
            raise CommandError(
                "Conciliação incompleta; revise as pendências sem repetir cobranças.",
            )
