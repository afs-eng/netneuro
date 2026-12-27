"""Cliente individual Sandbox. CPF somente em memória durante a requisição."""

import logging
import re

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from rest_framework.exceptions import APIException

from .asaas import AsaasRejected, AsaasSandboxClient, require_sandbox, sandbox_enabled
from .care_views import Conflict
from .models import AsaasSandboxCustomer, Patient
from .serializers import age_at, cpf_digest

logger = logging.getLogger(__name__)


def schedule_registration(patient, cpf):
    if not sandbox_enabled():
        return

    def after_commit():
        try:
            ensure_customer(patient, cpf)
        except APIException:
            # Falha no PSP não desfaz a conta já gravada; categoria sem dados pessoais.
            logger.warning('asaas_customer registration=pending')
        except Exception:
            # Fronteira pós-commit: não devolver 500 induzindo novo cadastro da conta.
            # Nunca logar traceback, dados da requisição ou mensagem do PSP.
            logger.error('asaas_customer registration=internal_failure')

    transaction.on_commit(after_commit)


def eligible_patient(patient):
    return (patient.account_id and patient.account.is_active
            and patient.account.role == 'patient' and patient.cpf_digest
            and age_at(patient.birth_date, timezone.localdate()) >= 18)


def validate_customer(data, binding, patient):
    digits = re.sub(r'[.\-]', '', str(data.get('cpfCnpj', '')))
    if (not isinstance(data.get('id'), str)
            or not re.fullmatch(r'cus_[A-Za-z0-9_-]{1,124}', data['id'])
            or data.get('externalReference') != str(binding.reference)
            or data.get('deleted', False) is not False
            or not re.fullmatch(r'[0-9]{11}', digits)
            or not constant_time_compare(cpf_digest(digits), patient.cpf_digest)):
        raise Conflict('Cliente de pagamento divergente. Procure o suporte; não crie outro.')


def store_customer(binding, data, patient):
    validate_customer(data, binding, patient)
    try:
        with transaction.atomic():
            stored = AsaasSandboxCustomer.objects.select_for_update().get(pk=binding.pk)
            if stored.customer_id and stored.customer_id != data['id']:
                raise Conflict('Vínculo de pagamento divergente. Procure o suporte.')
            stored.customer_id = data['id']
            stored.status = 'ready'
            stored.save(update_fields=['customer_id', 'status', 'updated_at'])
    except IntegrityError:
        raise Conflict('Cliente de pagamento já vinculado. Procure o suporte.') from None
    return stored


def ensure_customer(patient, cpf=None):
    require_sandbox()
    with transaction.atomic():
        patient = Patient.objects.select_for_update().get(pk=patient.pk)
        if not eligible_patient(patient):
            raise Conflict('Complete primeiro seu cadastro de paciente adulto.')
        if cpf is not None and not constant_time_compare(cpf_digest(cpf), patient.cpf_digest):
            raise Conflict('O CPF deve corresponder ao cadastro. Não foi alterado.')
        binding, _ = AsaasSandboxCustomer.objects.get_or_create(patient=patient)
        if binding.status == 'ready':
            return binding
    client = AsaasSandboxClient()
    # Apenas referência aleatória; CPF nunca em query string ou logs.
    result = client.find_customers(str(binding.reference))
    matches = result.get('data')
    if (type(result.get('totalCount')) is int and result['totalCount'] == 1
            and result.get('hasMore') is False and isinstance(matches, list)
            and len(matches) == 1 and isinstance(matches[0], dict)):
        return store_customer(binding, matches[0], patient)
    if not (type(result.get('totalCount')) is int and result['totalCount'] == 0
            and result.get('hasMore') is False and matches == []):
        raise Conflict('Cadastro de pagamento ambíguo. Procure o suporte; não crie outro.')
    # Reconsultar e reivindicar sob lock: só new/rejected pode enviar POST.
    # Resultado vazio NÃO prova ausência após timeout/interrupção ou em concorrência.
    with transaction.atomic():
        stored = AsaasSandboxCustomer.objects.select_for_update().get(pk=binding.pk)
        if stored.status == 'ready':
            return stored
        if stored.status not in ('new', 'rejected'):
            raise Conflict('Criação do cliente ainda incerta. Verifique novamente ou procure '
                           'o suporte. Não é necessário criar outra conta.')
        if cpf is None:
            raise Conflict('Regularize o vínculo Pix em Meus dados com o CPF do cadastro.')
        stored.status = 'creating'
        stored.save(update_fields=['status', 'updated_at'])
    try:
        data = client.create_customer(name=patient.full_name, cpf=cpf,
                                      reference=str(binding.reference))
        return store_customer(binding, data, patient)
    except APIException as exc:
        # Recuperação concorrente pode ter concluído: nunca apagar um vínculo pronto.
        AsaasSandboxCustomer.objects.filter(pk=binding.pk, status='creating').update(
            status='rejected' if isinstance(exc, AsaasRejected) else 'uncertain',
            updated_at=timezone.now(),
        )
        if isinstance(exc, AsaasRejected):
            raise Conflict('Cadastro de pagamento recusado. Confira os dados fictícios e '
                           'regularize o vínculo em Meus dados.') from None
        raise
