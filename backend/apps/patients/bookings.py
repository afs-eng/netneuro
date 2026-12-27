"""Núcleo transacional. Não chama PSP, não faz estorno e não cria sala de vídeo.

Todos os escritores de capacidade usam paciente -> profissional -> vínculo -> consulta.
O lock da profissional é compartilhado com a edição da disponibilidade.
"""

from datetime import datetime, timedelta

from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.accounts.notifications import queue_consultation
from apps.professionals.availability import BRASILIA, public_availability, today_in_brasilia
from apps.professionals.models import AvailabilitySchedule, Professional, SchedulingPreferences

from .care_views import Conflict, eligible
from .models import CareRelationship, Consultation, ConsultationEvent, Patient, PaymentReceipt
from .serializers import age_at

POLICY_VERSION = "2026-12-08"
CONTACT_LEAD = timedelta(minutes=10)


def occupied(now=None):
    return Consultation.objects.filter(
        Q(status="confirmed") | Q(status="reserved", expires_at__gt=now or timezone.now()),
    )


def event(consultation, kind, actor=None):
    saved = ConsultationEvent.objects.create(
        consultation=consultation, kind=kind, actor=actor, revision=consultation.revision,
        starts_at=consultation.starts_at, ends_at=consultation.ends_at,
    )
    queue_consultation(saved)


def lock_context(patient_id, professional_id):
    patient = get_object_or_404(
        Patient.objects.select_for_update(of=("self",)).select_related("account"), pk=patient_id,
    )
    profile = get_object_or_404(
        Professional.objects.select_for_update(of=("self",)).select_related("user"),
        pk=professional_id,
    )
    link = CareRelationship.objects.select_for_update().filter(
        patient=patient, professional=profile,
    ).first()
    return patient, profile, link


def require_eligible(patient, profile, link):
    if not eligible(profile):
        raise NotFound("Profissional não disponível para agendamento.")
    if (patient.account_id is None or not patient.account.is_active
            or patient.account.role != "patient"
            or age_at(patient.birth_date, today_in_brasilia()) < 18):
        raise PermissionDenied("Este fluxo requer autocadastro de paciente adulto.")
    if link and (link.closure_reason == "professional_decision"
                 or (link.status == "active" and link.closure_requested_at)):
        raise Conflict("Agendamento indisponível com esta profissional. Procure o suporte.")


def slot_interval(profile, starts_at):
    day = starts_at.astimezone(BRASILIA).date()
    if not today_in_brasilia() <= day <= today_in_brasilia() + timedelta(days=90):
        raise ValidationError("Escolha uma data nos próximos 90 dias.")
    preferences = SchedulingPreferences.objects.filter(professional=profile).first()
    schedule = AvailabilitySchedule.objects.filter(professional=profile).first()
    availability = public_availability(schedule, preferences, day, day)
    for slot in availability["days"][0]["slots"]:
        if datetime.fromisoformat(slot["starts_at"]) == starts_at:
            end = datetime.fromisoformat(slot["ends_at"])
            return end, end + timedelta(minutes=preferences.break_minutes)
    raise Conflict("Este horário não está mais disponível. Consulte novamente a agenda.")


def require_capacity(patient, profile, starts_at, ends_at, blocked_until, exclude=None):
    rows = occupied().exclude(pk=exclude)
    if rows.filter(Consultation.for_professional(profile),
                   starts_at__lt=blocked_until, blocked_until__gt=starts_at).exists():
        raise Conflict("O horário já está reservado. Escolha outro horário.")
    if rows.filter(Consultation.for_patient(patient),
                   starts_at__lt=ends_at, ends_at__gt=starts_at).exists():
        raise Conflict("Você já possui uma reserva ou consulta neste período.")


@transaction.atomic
def reserve(user, professional_id, starts_at):
    patient = Patient.objects.filter(account=user).first()
    if patient is None or not patient.cpf_digest or not patient.phone:
        raise ValidationError("Complete os dados do paciente antes de pagar.")
    patient, profile, link = lock_context(patient.pk, professional_id)
    require_eligible(patient, profile, link)
    existing = occupied().filter(Consultation.for_patient(patient), status="reserved").first()
    if existing:
        if existing.professional.pk == profile.pk and existing.starts_at == starts_at:
            return existing, False
        raise Conflict("Cancele sua reserva pendente ou aguarde a expiração para escolher outra.")
    end, blocked = slot_interval(profile, starts_at)
    require_capacity(patient, profile, starts_at, end, blocked)
    now = timezone.now()
    consultation = Consultation.objects.create(
        direct_patient=patient, direct_professional=profile,
        starts_at=starts_at, ends_at=end, blocked_until=blocked,
        expires_at=min(now + timedelta(minutes=15), starts_at), policy_version=POLICY_VERSION,
    )
    event(consultation, "reserved", user)
    return consultation, True


def lock_consultation(consultation):
    patient, profile, link = lock_context(consultation.patient.pk, consultation.professional.pk)
    row = Consultation.objects.select_for_update().get(pk=consultation.pk)
    return row, patient, profile, link


def patient_contact_allowed(row):
    # Cada ação altera a revisão. Remarcar ou revogar invalida a autorização anterior.
    return any(item.kind == "contact_allowed" and item.revision == row.revision
               and item.actor_id == row.patient.account_id for item in row.events.all())


def revoke_on_phone_change(patient, user):
    """Chamado com o paciente bloqueado, na mesma transação da troca de número."""
    visits = Consultation.objects.filter(
        Consultation.for_patient(patient), status="confirmed", ends_at__gt=timezone.now(),
    ).select_for_update(of=("self",)).order_by("pk").prefetch_related("events")
    for row in visits:
        if patient_contact_allowed(row):
            row.revision += 1
            row.save(update_fields=["revision"])
            event(row, "contact_revoked", user)


def require_contact(row):
    if (row.status != "confirmed" or row.payment_status != "paid" or row.needs_review
            or timezone.now() >= row.ends_at):
        raise Conflict("Contato disponível apenas para consulta paga, confirmada, "
                       "sem pendências e ainda não encerrada.")


@transaction.atomic
def change_contact_consent(consultation, user, revision, decision):
    row, patient, profile, link = lock_consultation(consultation)
    if user.role != "patient" or patient.account_id != user.pk:
        raise PermissionDenied()
    if row.revision != revision:
        raise Conflict("A consulta mudou. Recarregue as consultas antes de continuar.")
    allow = decision == "allow"
    if allow:
        require_contact(row)
        require_eligible(patient, profile, link)
        if not patient.phone:
            raise Conflict("Seu cadastro não possui um telefone. Inicie a conversa você mesmo.")
    if patient_contact_allowed(row) != allow:
        row.revision += 1
        row.save(update_fields=["revision"])
        event(row, "contact_allowed" if allow else "contact_revoked", user)
    return row


@transaction.atomic
def whatsapp_contact(consultation, user):
    row, patient, profile, link = lock_consultation(consultation)
    require_contact(row)
    require_eligible(patient, profile, link)
    if timezone.now() < row.starts_at - CONTACT_LEAD:
        raise Conflict("O WhatsApp será liberado 10 minutos antes do horário da consulta.")
    if user.role == "professional" and user.pk == profile.user_id:
        if not patient_contact_allowed(row):
            raise Conflict("O paciente ainda não autorizou o contato nesta consulta.")
        return patient.phone
    if user.role == "patient" and user.pk == patient.account_id:
        return profile.whatsapp_phone
    raise PermissionDenied()


@transaction.atomic
def change_consultation(consultation, user, revision, action, starts_at=None):
    row, patient, profile, link = lock_consultation(consultation)
    if row.revision != revision:
        raise Conflict("A consulta mudou. Recarregue antes de continuar.")
    now = timezone.now()
    if row.status == "reserved":
        if action != "cancel" or row.expires_at <= now:
            raise Conflict("A reserva não permite esta operação.")
        row.status = "cancelled"
    elif row.status == "confirmed":
        if action == "reschedule":
            require_eligible(patient, profile, link)
            if row.needs_review or row.starts_at - now < timedelta(hours=24):
                raise Conflict("Remarcação tardia ou pendente de análise. Procure a administração.")
            if starts_at - now < timedelta(hours=24):
                raise ValidationError("A nova data também precisa de antecedência de 24 horas.")
            end, blocked = slot_interval(profile, starts_at)
            require_capacity(patient, profile, starts_at, end, blocked, exclude=row.pk)
            event(row, "rescheduled_from", user)
            row.starts_at, row.ends_at, row.blocked_until = starts_at, end, blocked
        elif row.starts_at - now < timedelta(hours=24) and user.role == "patient":
            row.needs_review = True
            action = "late_cancellation_requested"
        else:
            row.status = "cancelled"
            row.payment_status = "refund_requested"
    else:
        raise Conflict("O desfecho desta consulta já foi registrado.")
    row.revision += 1
    row.save()
    event(row, action, user)
    return row


@transaction.atomic
def record_outcome(consultation, user, revision, outcome, *, actual_ended_at=None):
    from rest_framework.exceptions import PermissionDenied

    from .models import ConsultationCompletion
    from .remuneration import record_entry

    row, _, profile, _ = lock_consultation(consultation)
    if (user.role != 'professional' or not user.is_active
            or profile.user_id != user.pk or not eligible(profile)):
        raise PermissionDenied('Somente a profissional ativa responsável registra o desfecho.')
    if row.revision != revision or row.status != "confirmed":
        raise Conflict("A consulta mudou ou já possui desfecho.")
    now = timezone.now()
    if now < row.ends_at:
        raise Conflict("Registre o desfecho somente após o horário final da consulta.")
    if outcome not in ('completed', 'patient_absent', 'professional_absent'):
        raise ValidationError('Desfecho inválido.')
    if outcome == 'completed':
        if (not isinstance(actual_ended_at, datetime) or timezone.is_naive(actual_ended_at)
                or not row.starts_at < actual_ended_at <= now):
            raise ValidationError({'actual_ended_at': 'Informe término posterior ao início, '
                                   'não futuro, com fuso horário.'})
    elif actual_ended_at is not None:
        raise ValidationError({'actual_ended_at': 'Ausência não possui término declarado.'})
    row.status = outcome
    row.needs_review = row.needs_review or outcome != "completed"
    if outcome == "professional_absent":
        row.payment_status = "refund_requested"
    row.revision += 1
    row.save()
    if outcome == 'completed':
        completion = ConsultationCompletion.objects.create(
            consultation=row, ended_at=actual_ended_at, recorded_by=user,
            consultation_revision=row.revision,
        )
        record_entry(completion, row, profile)
    event(row, outcome, user)
    return row


@transaction.atomic
def apply_verified_payment(*, checkout_reference, provider, payment_id, amount_cents,
                           currency, paid_at):
    """Porta interna para adaptador que valide assinatura, conta recebedora e consulte
    o PSP. Não expor como endpoint/ação de admin para aprovar dados do navegador.
    Testes exercitam esta porta com recibos sintéticos; não provam integração externa.
    """
    consultation = get_object_or_404(Consultation, checkout_reference=checkout_reference)
    row, patient, profile, link = lock_consultation(consultation)
    previous = PaymentReceipt.objects.filter(provider=provider, payment_id=payment_id).first()
    if previous:
        if (previous.consultation_id != row.pk or previous.amount_cents != amount_cents
                or previous.currency != currency or previous.paid_at != paid_at):
            raise Conflict("Identificador de pagamento incompatível; requer conciliação.")
        return previous
    confirm = (row.status == "reserved" and row.payment_status == "not_configured"
               and amount_cents == row.amount_cents and currency == row.currency
               and row.created_at <= paid_at < row.expires_at
               and paid_at <= timezone.now() < row.starts_at)
    if confirm:
        try:
            require_eligible(patient, profile, link)
            require_capacity(patient, profile, row.starts_at, row.ends_at, row.blocked_until,
                             exclude=row.pk)
        except (Conflict, PermissionDenied, NotFound):
            confirm = False
    receipt = PaymentReceipt.objects.create(
        consultation=row, provider=provider, payment_id=payment_id, amount_cents=amount_cents,
        currency=currency, paid_at=paid_at, result="confirmed" if confirm else "review",
    )
    if confirm:
        row.status, row.payment_status = "confirmed", "paid"
    else:
        row.needs_review = True
        if row.status == "reserved":
            row.status, row.payment_status = "cancelled", "review"
    row.revision += 1
    row.save()
    event(row, "payment_confirmed" if confirm else "payment_review")
    return receipt
