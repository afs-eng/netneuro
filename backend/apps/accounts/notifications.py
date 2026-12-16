from datetime import timedelta
from math import ceil

from django.conf import settings
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import MailJob

CODE_LIFETIME = timedelta(minutes=15)
EVENTS = ('payment_confirmed', 'reschedule', 'cancel', 'late_cancellation_requested')


def fingerprint(user):
    return salted_hmac('mail.account', user.email_digest + user.password,
                       algorithm='sha256').hexdigest()


def code_for(job):
    value = f'{job.pk}:{job.kind}:{job.fingerprint}:{job.created.isoformat()}'
    digest = salted_hmac('mail.code', value, algorithm='sha256').hexdigest()
    return f'{int(digest, 16) % 100_000_000:08d}'


def eligible(user, kind):
    if not user or not user.is_active or not user.email:
        return False
    if kind == 'verify':
        return not user.email_verified
    return (user.email_verified and user.has_usable_password()
            and not user.is_staff and not user.is_superuser)


def queue_code(user, kind):
    # O chamador bloqueia a conta ou acaba de criá-la na mesma transação.
    if not settings.MAIL_ENABLED or not eligible(user, kind):
        return 'ineligible', 0
    now = timezone.now()
    jobs = MailJob.objects.filter(user=user, kind=kind)
    key = fingerprint(user)
    recent = jobs.filter(created__gt=now - timedelta(hours=1)).order_by('created')
    if recent.count() >= 5:
        # A janela móvel libera um pedido quando o mais antigo sair dela.
        wait = recent.first().created + timedelta(hours=1) - now
        return 'hour_limit', max(1, ceil(wait.total_seconds()))
    latest = jobs.filter(fingerprint=key).order_by('-created').first()
    if latest and latest.created > now - timedelta(minutes=1):
        wait = latest.created + timedelta(minutes=1) - now
        return 'minute_limit', max(1, ceil(wait.total_seconds()))
    jobs.filter(sent=None, due__isnull=False).update(
        processing_result=MailJob.ProcessingResult.SUPERSEDED,
    )
    jobs.update(due=None, failures=5)
    MailJob.objects.create(user=user, kind=kind, fingerprint=key)
    return 'queued', 60


def queue_consultation(event):
    if not settings.MAIL_ENABLED or event.kind not in EVENTS:
        return
    row = event.consultation
    if row.payment_status not in ('paid', 'refund_requested'):
        return
    now = timezone.now()
    for user in (row.patient.account, row.professional.user):
        if not user or not user.is_active or not user.email_verified:
            continue
        MailJob.objects.get_or_create(user=user, event=event, kind=event.kind,
                                      defaults={'fingerprint': user.email_digest})
        reminder = event.starts_at - timedelta(hours=1)
        if event.kind in ('payment_confirmed', 'reschedule') and reminder > now:
            MailJob.objects.get_or_create(user=user, event=event, kind='reminder', defaults={
                'fingerprint': user.email_digest, 'due': reminder,
            })


def message(job):
    user = job.user
    now = timezone.now()
    if job.kind in ('reset', 'verify'):
        if (not eligible(user, job.kind) or fingerprint(user) != job.fingerprint or
                job.created + CODE_LIFETIME <= now or job.failures >= 5):
            return
        action = 'confirmar seu e-mail' if job.kind == 'verify' else 'redefinir sua senha'
        return (f'Para {action} na NetNeuro, use o código: {code_for(job)}.\n'
                'Válido por 15 minutos a partir da solicitação. Não compartilhe o código. '
                'Se não fez o pedido, ignore esta mensagem.')

    if not user.is_active or not user.email_verified or job.fingerprint != user.email_digest:
        return
    event = job.event
    row = event.consultation
    patient = user.role == 'patient' and user.pk == row.patient.account_id
    professional = user.role == 'professional' and user.pk == row.professional.user_id
    if not (patient or professional) or row.starts_at != event.starts_at:
        return
    if row.events.filter(pk__gt=event.pk, kind__in=EVENTS).exists():
        return
    if job.kind == 'cancel' and row.status == 'cancelled':
        text = 'Agendamento cancelado'
    elif job.kind == 'late_cancellation_requested' and row.needs_review:
        text = 'Pedido de cancelamento em análise'
    elif (row.status == 'confirmed' and row.payment_status == 'paid' and
          not row.needs_review and row.starts_at > now):
        text = {
            'payment_confirmed': ('Pagamento de teste e agendamento confirmados' if patient
                                  else 'Novo agendamento confirmado'),
            'reschedule': 'Agendamento remarcado', 'reminder': 'Lembrete de agendamento',
        }[job.kind]
    else:
        return
    start = timezone.localtime(event.starts_at).strftime('%d/%m/%Y às %H:%M')
    return f'{text}: {start} (Brasília). Consulte Minhas consultas na NetNeuro.'
