from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.tasks import deliver_mail


class Command(BaseCommand):
    help = 'Processa uma vez até 50 e-mails pendentes, sem depender do broker.'

    def handle(self, *args, **options):
        if not settings.MAIL_ENABLED:
            raise CommandError('Envio desativado. Confira NETNEURO_MAIL_ENABLED.')
        deliver_mail()
