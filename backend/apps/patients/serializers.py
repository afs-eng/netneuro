import re

from django.db import transaction
from django.utils import timezone
from django.utils.crypto import salted_hmac
from rest_framework import serializers

from .models import GuardianProfile, Patient, Responsibility


class StrictInputSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if isinstance(data, dict) and set(data) - set(self.fields):
            raise serializers.ValidationError({
                "non_field_errors": ["O cadastro contém campos não permitidos."],
            })
        return super().to_internal_value(data)


def age_at(birth, today):
    return today.year - birth.year - ((today.month, today.day) < (birth.month, birth.day))


def cpf_digest(digits):
    return salted_hmac('netneuro.patient.cpf', digits, algorithm='sha256').hexdigest()


def normalize_phone(value):
    digits = re.sub(r"[ ()-]", "", value).removeprefix("+55")
    if not re.fullmatch(r"[1-9][1-9](?:9[0-9]{8}|[2-5][0-9]{7})", digits):
        raise serializers.ValidationError("Informe um telefone brasileiro com DDD.")
    return "+55" + digits


def validate_adult_birth(value):
    if not 18 <= age_at(value, timezone.localdate()) <= 125:
        raise serializers.ValidationError("Confira a data. Cadastro para maiores de 18 anos.")


class PatientContactInput(StrictInputSerializer):
    cpf = serializers.RegexField(r"^(?:[0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2})$",
                                 write_only=True, max_length=14)
    phone = serializers.CharField(max_length=24, write_only=True)

    def validate_cpf(self, value):
        digits = re.sub(r"\D", "", value)
        for size in (9, 10):
            total = sum(int(d) * (size + 1 - i) for i, d in enumerate(digits[:size]))
            if len(set(digits)) == 1 or (total * 10 % 11) % 10 != int(digits[size]):
                raise serializers.ValidationError("Confira os dígitos do CPF.")
        # Transitório: somente para o callback pós-commit. Não vai para validated_data,
        # modelos, respostas, cache ou fila. Cadastros antigos conservam apenas o digest.
        self.billing_cpf = digits
        return cpf_digest(digits)

    validate_phone = staticmethod(normalize_phone)

    def validate(self, attrs):
        attrs["cpf_digest"] = attrs.pop("cpf")
        return attrs


class AdultRegistrationInput(PatientContactInput):
    birth_date = serializers.DateField(validators=[validate_adult_birth])


class GuardianInputSerializer(StrictInputSerializer):
    birth_date = serializers.DateField()

    def validate_birth_date(self, value):
        if age_at(value, timezone.localdate()) < 18:
            raise serializers.ValidationError("O responsável deve ter 18 anos ou mais.")
        return value


class GuardianSerializer(serializers.ModelSerializer):
    class Meta:
        model = GuardianProfile
        fields = ("birth_date", "created_at")
        read_only_fields = fields


class MinorInputSerializer(StrictInputSerializer):
    full_name = serializers.CharField(max_length=150)
    birth_date = serializers.DateField()
    relationship = serializers.ChoiceField(choices=Responsibility.Relationship.choices)

    def validate_birth_date(self, value):
        today = timezone.localdate()
        if value > today or age_at(value, today) >= 18:
            raise serializers.ValidationError(
                "Informe o nascimento de uma pessoa menor de 18 anos.",
            )
        return value

    @transaction.atomic
    def create(self, validated_data):
        relationship = validated_data.pop("relationship")
        patient = Patient.objects.create(**validated_data)
        return Responsibility.objects.create(
            guardian=self.context["guardian"], patient=patient, relationship=relationship,
        )


class MinorSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="patient.full_name", read_only=True)
    birth_date = serializers.DateField(source="patient.birth_date", read_only=True)

    class Meta:
        model = Responsibility
        fields = ("id", "full_name", "birth_date", "relationship", "status", "created_at")
        read_only_fields = fields
