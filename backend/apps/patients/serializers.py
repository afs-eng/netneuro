from django.db import transaction
from django.utils import timezone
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
