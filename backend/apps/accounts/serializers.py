import uuid

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Value
from django.db.models.functions import Lower, Trim
from rest_framework import serializers

from apps.patients.models import Patient
from apps.patients.serializers import AdultRegistrationInput
from apps.professionals.models import Professional

from .models import User


class CurrentUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "first_name", "last_name", "email", "role")
        read_only_fields = fields


class RegistrationSerializer(serializers.ModelSerializer):
    patient = AdultRegistrationInput(required=False, write_only=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
    email = serializers.EmailField(max_length=254)
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)
    role = serializers.ChoiceField(choices=User.Role.choices)
    crp = serializers.RegexField(r"^[0-9]{2}/[0-9]{4,7}$", required=False)
    specialty = serializers.CharField(max_length=120, required=False)
    approach = serializers.CharField(max_length=150, required=False)

    class Meta:
        model = User
        fields = ("username", "password", "first_name", "last_name", "email", "role",
                  "crp", "specialty", "approach", "patient")
        # Compatibilidade temporária com o frontend anterior. Novos formulários omitem username.
        extra_kwargs = {"username": {"required": False}}

    def validate_email(self, value):
        value = value.strip()
        if User.objects.annotate(email_key=Lower(Trim("email"))).filter(
            email_key=Lower(Trim(Value(value))),
        ).exists():
            raise serializers.ValidationError(
                "Não foi possível criar a conta com esses dados. Se já tem cadastro, tente entrar.",
            )
        return value

    def to_internal_value(self, data):
        if not isinstance(data, dict):
            return super().to_internal_value(data)
        unknown = set(data) - set(self.fields)
        if unknown:
            raise serializers.ValidationError({
                "non_field_errors": ["O cadastro contém campos não permitidos."]
            })
        return super().to_internal_value(data)

    def validate(self, attrs):
        professional_fields = ("crp", "specialty", "approach")
        if "patient" in attrs:
            if attrs["role"] != User.Role.PATIENT:
                raise serializers.ValidationError("Dados exclusivos de paciente adulto.")
            if len(f"{attrs['first_name']} {attrs['last_name']}") > 150:
                raise serializers.ValidationError({"first_name": "Nome completo muito longo."})
        if attrs["role"] == User.Role.PROFESSIONAL:
            errors = {field: "Campo obrigatório para profissionais."
                      for field in professional_fields if not attrs.get(field)}
            if errors:
                raise serializers.ValidationError(errors)
            if len(f"{attrs['first_name']} {attrs['last_name']}") > 150:
                raise serializers.ValidationError({"first_name": "Nome completo muito longo."})
        elif any(field in attrs for field in professional_fields):
            raise serializers.ValidationError("Dados profissionais exigem perfil de profissional.")
        user = User(**{key: value for key, value in attrs.items()
                      if key not in (*professional_fields, "password", "patient")})
        try:
            validate_password(attrs["password"], user)
        except ValidationError as error:
            raise serializers.ValidationError({"password": error.messages}) from error
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        patient_data = validated_data.pop("patient", None)
        professional_data = {
            field: validated_data.pop(field) for field in ("crp", "specialty", "approach")
            if field in validated_data
        }
        validated_data.setdefault("username", f"account_{uuid.uuid4().hex}")
        user = User.objects.create_user(**validated_data)
        if patient_data:
            from apps.patients.asaas_customers import schedule_registration
            patient = Patient.objects.create(account=user, full_name=user.get_full_name(),
                                             **patient_data)
            schedule_registration(patient, self.fields['patient'].billing_cpf)
        if user.role == User.Role.PROFESSIONAL:
            Professional.objects.create(
                user=user, display_name=user.get_full_name(), **professional_data
            )
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254, required=False)
    # Remover apenas em incremento posterior, depois de drenar clientes antigos.
    username = serializers.CharField(max_length=150, required=False)
    password = serializers.CharField(trim_whitespace=False, max_length=128, write_only=True)

    def to_internal_value(self, data):
        if isinstance(data, dict) and set(data) - set(self.fields):
            raise serializers.ValidationError("O login contém campos não permitidos.")
        return super().to_internal_value(data)

    def validate(self, attrs):
        if ("email" in attrs) == ("username" in attrs):
            raise serializers.ValidationError("Informe e-mail e senha para entrar.")
        if "email" in attrs:
            attrs["email"] = attrs["email"].strip()
        return attrs
