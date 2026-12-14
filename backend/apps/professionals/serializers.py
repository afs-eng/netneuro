from django.http import QueryDict
from rest_framework import serializers

from .models import Professional


class PublicProfessionalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Professional
        fields = ("id", "display_name", "crp", "specialty", "approach", "bio")
        read_only_fields = fields


class OwnProfessionalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Professional
        fields = ("id", "display_name", "crp", "specialty", "approach", "bio",
                  "review_status", "crp_verified_at", "revision", "whatsapp_phone")
        read_only_fields = fields


class ProfessionalUpdateSerializer(serializers.Serializer):
    revision = serializers.IntegerField(min_value=1)
    display_name = serializers.CharField(max_length=150, required=False)
    specialty = serializers.CharField(max_length=120, required=False)
    approach = serializers.CharField(max_length=150, required=False)
    bio = serializers.CharField(max_length=2000, allow_blank=True, required=False)
    whatsapp_phone = serializers.CharField(
        max_length=16, allow_blank=True, required=False,
        validators=Professional._meta.get_field("whatsapp_phone").validators,
    )

    def to_internal_value(self, data):
        # Em PATCH, campo enviado vazio deve ser validado, não tratado como ausente.
        if isinstance(data, QueryDict):
            data = data.dict()
        if isinstance(data, dict) and set(data) - set(self.fields):
            raise serializers.ValidationError({
                "non_field_errors": ["A edição contém campos não permitidos."]
            })
        return super().to_internal_value(data)


class SchedulingPreferencesSerializer(serializers.Serializer):
    session_duration_minutes = serializers.IntegerField(min_value=50, max_value=60)
    break_minutes = serializers.IntegerField(min_value=15, max_value=30)
    revision = serializers.IntegerField(min_value=0)

    def to_internal_value(self, data):
        if isinstance(data, QueryDict):
            data = data.dict()
        if isinstance(data, dict) and set(data) - set(self.fields):
            raise serializers.ValidationError({
                "non_field_errors": ["A configuração contém campos não permitidos."]
            })
        return super().to_internal_value(data)
