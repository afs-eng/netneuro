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
                  "review_status", "crp_verified_at")
        read_only_fields = fields
