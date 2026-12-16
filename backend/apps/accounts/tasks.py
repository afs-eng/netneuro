import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.db import close_old_connections
from django.utils import timezone

from .brevo import BrevoRejected
from .models import MailJob
from .notifications import message

logger = logging.getLogger(__name__)


@shared_task(ignore_result=True)
def deliver_mail():
    process_batch()


def process_web_mail(stop):
    while not stop.is_set():
        try:
            process_batch(stop)
        except Exception:
            # O erro do provedor ou do banco pode incluir dados privados.
            logger.error('Falha ao processar a fila de e-mails. Nova tentativa em 15 segundos.')
        finally:
            close_old_connections()
        stop.wait(15)


def process_batch(stop=None):
    if not settings.MAIL_ENABLED:
        return
    pending = MailJob.objects.filter(due__lte=timezone.now(), sent=None).order_by('due')
    for job in list(pending[:50]):
        if stop is not None and stop.is_set():
            break
        # Reserva com prazo: não manter uma transação aberta durante o envio.
        lease = timezone.now() + timedelta(minutes=2)
        owner = MailJob.objects.filter(pk=job.pk, due=job.due, sent=None)
        if not owner.update(due=lease, attempts=job.attempts + 1):
            continue
        claimed = MailJob.objects.filter(pk=job.pk, due=lease)
        body = message(job)
        if not body:
            claimed.update(due=None, processing_result=MailJob.ProcessingResult.OBSOLETE)
            continue
        try:
            if send_mail('NetNeuro | Aviso da sua conta', body, None, [job.user.email]) != 1:
                raise OSError
        except BrevoRejected:
            logger.warning('Envio recusado pelo provedor. Confira credenciais e remetente.')
            claimed.update(due=None, processing_result=MailJob.ProcessingResult.REJECTED)
        except (OSError, ValueError):
            logger.warning('Falha no envio de e-mail; tentativa %s', job.attempts + 1)
            retry = timezone.now() + timedelta(seconds=30 * 2 ** job.attempts)
            claimed.update(due=retry if job.attempts < 3 else None,
                           processing_result='' if job.attempts < 3
                           else MailJob.ProcessingResult.EXHAUSTED)
        else:
            claimed.update(due=None, sent=timezone.now(), processing_result='')
