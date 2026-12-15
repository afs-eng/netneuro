"""Processamento de e-mails enquanto a API de homologação estiver ativa."""
from threading import Event, Thread


def post_worker_init(worker):
    from django.conf import settings

    if not settings.MAIL_IN_WEB:
        return

    from apps.accounts.tasks import process_web_mail

    worker.mail_stop = Event()
    worker.mail_thread = Thread(
        target=process_web_mail, args=(worker.mail_stop,), name='mail', daemon=True,
    )
    worker.mail_thread.start()
    worker.log.info('Fila de e-mails ativa na API de homologação.')


def worker_exit(server, worker):
    if hasattr(worker, 'mail_stop'):
        worker.mail_stop.set()
        worker.mail_thread.join(timeout=12)
