from datetime import timedelta

from rest_framework import serializers

from .availability import today_in_brasilia


class StrictSerializer(serializers.Serializer):
    def to_internal_value(self, data):
        if isinstance(data, dict) and set(data) - set(self.fields):
            raise serializers.ValidationError({
                "non_field_errors": ["Há campos não permitidos na configuração da agenda."]
            })
        return super().to_internal_value(data)


class WindowSerializer(StrictSerializer):
    start = serializers.RegexField(r"^(?:[01]\d|2[0-3]):[0-5]\d$")
    end = serializers.RegexField(r"^(?:[01]\d|2[0-3]):[0-5]\d$")

    def validate(self, attrs):
        if attrs["start"] >= attrs["end"]:
            raise serializers.ValidationError("O fim deve ser posterior ao início no mesmo dia.")
        return attrs


def validate_windows(windows):
    ordered = sorted(windows, key=lambda item: item["start"])
    if len(ordered) > 4:
        raise serializers.ValidationError("Use no máximo quatro faixas por dia.")
    if any(previous["end"] > current["start"] for previous, current in zip(ordered, ordered[1:])):
        raise serializers.ValidationError("As faixas do mesmo dia não podem se sobrepor.")
    return ordered


class WeeklyWindowSerializer(WindowSerializer):
    weekday = serializers.IntegerField(min_value=0, max_value=6)


class DateExceptionSerializer(StrictSerializer):
    date = serializers.DateField(input_formats=["%Y-%m-%d"])
    windows = WindowSerializer(many=True, allow_empty=True, max_length=4)

    def validate_windows(self, value):
        return validate_windows(value)

    def validate(self, attrs):
        attrs["date"] = attrs["date"].isoformat()
        return attrs


class AvailabilityScheduleSerializer(StrictSerializer):
    revision = serializers.IntegerField(min_value=0)
    weekly = WeeklyWindowSerializer(many=True, allow_empty=True, max_length=28)
    exceptions = DateExceptionSerializer(many=True, allow_empty=True, max_length=90)

    def validate_weekly(self, value):
        for weekday in range(7):
            validate_windows([item for item in value if item["weekday"] == weekday])
        return sorted(value, key=lambda item: (item["weekday"], item["start"]))

    def validate_exceptions(self, value):
        if len({item["date"] for item in value}) != len(value):
            raise serializers.ValidationError("Informe apenas uma exceção por data.")
        return sorted(value, key=lambda item: item["date"])


class AvailabilityRangeSerializer(serializers.Serializer):
    start = serializers.DateField(required=False, input_formats=["%Y-%m-%d"])
    end = serializers.DateField(required=False, input_formats=["%Y-%m-%d"])

    def validate(self, attrs):
        today = today_in_brasilia()
        horizon = today + timedelta(days=90)
        start = attrs.get("start", today)
        end = attrs.get("end", min(start + timedelta(days=13), horizon))
        if not today <= start <= end <= horizon or (end - start).days >= 31:
            raise serializers.ValidationError(
                "Consulte até 31 dias por vez, entre hoje e os próximos 90 dias."
            )
        return {"start": start, "end": end}
