from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q
from rest_framework.exceptions import APIException

from apps.patients.asaas_payments import CHECK_FAILURES, available, verify_payment
from apps.patients.models import AsaasSandboxPayment


class Command(BaseCommand):
    help = "Concilia Pix Asaas Sandbox existentes; nunca cria cobrança nem transferência."

    def add_arguments(self, parser):
        parser.add_argument("--after-id", type=int, default=0)
        parser.add_argument("--limit", type=int, default=100)
        parser.add_argument("--retry-failures", action="store_true",
                            help="Reexamina falhas e criações incertas; comece com after-id 0.")

    def handle(self, *args, **options):
        if not available():
            raise CommandError("Asaas Sandbox não habilitado/configurado.")
        if not 1 <= options["limit"] <= 1000 or options["after_id"] < 0:
            raise CommandError("Use limit entre 1 e 1000 e after-id não negativo.")
        rows = AsaasSandboxPayment.objects.filter(pk__gt=options["after_id"])
        if options['retry_failures']:
            rows = rows.filter(Q(last_check_result__in=CHECK_FAILURES)
                               | Q(payment_id__isnull=True, creation_rejected=False))
        rows = rows.select_related(
            "consultation",
        ).order_by("pk")[:options["limit"]]
        checked = failures = last = 0
        counts = dict.fromkeys(('pending', 'received', 'review', 'refunded'), 0)
        for order in rows:
            last = order.pk
            try:
                result = verify_payment(order.consultation, allow_pending=True,
                                        source='reconciliation')
                counts[result._asaas_check_result] += 1
                checked += 1
            except APIException:
                failures += 1
        self.stdout.write(
            f"verificados={checked} aguardando={counts['pending']} "
            f"recebidos={counts['received']} em_analise={counts['review']} "
            f"estornados={counts['refunded']} falhas={failures} after_id={last}",
        )
        if failures:
            raise CommandError(
                "Conciliação incompleta; retome com --retry-failures --after-id 0. "
                "Não repita cobranças. A fila de gestão mostra os motivos técnicos.",
            )
