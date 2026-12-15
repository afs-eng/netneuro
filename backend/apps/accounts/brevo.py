import json
from http.client import HTTPException, HTTPSConnection

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class BrevoRejected(ValueError):
    """Recusa definitiva, sem guardar a resposta do provedor."""


class BrevoBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        sent = 0
        for message in email_messages:
            try:
                self._send(message)
            except (OSError, ValueError):
                if not self.fail_silently:
                    raise
            else:
                sent += 1
        return sent

    def _send(self, message):
        if (len(message.to) != 1 or message.cc or message.bcc or message.attachments
                or getattr(message, 'alternatives', None) or message.content_subtype != 'plain'):
            raise BrevoRejected('Apenas avisos individuais em texto simples.')
        data = {
            'sender': {'name': 'NetNeuro', 'email': settings.DEFAULT_FROM_EMAIL},
            'to': [{'email': message.to[0]}],
            'subject': message.subject,
            'textContent': message.body,
        }
        connection = HTTPSConnection('api.brevo.com', timeout=settings.EMAIL_TIMEOUT)
        try:
            connection.request('POST', '/v3/smtp/email', body=json.dumps(data).encode(), headers={
                'api-key': settings.BREVO_API_KEY,
                'Content-Type': 'application/json', 'Accept': 'application/json',
            })
            status = connection.getresponse().status
        except (HTTPException, OSError, ValueError):
            raise OSError('Falha de comunicação com a Brevo.') from None
        finally:
            connection.close()
        if status in (408, 429) or status >= 500:
            raise OSError('Brevo temporariamente indisponível.')
        if status != 201:
            raise BrevoRejected(f'Brevo: HTTP {status}')
