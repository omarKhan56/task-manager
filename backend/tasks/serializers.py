from rest_framework import serializers

from .models import STATUS_CHOICES


class TaskCreateSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    description = serializers.CharField(
        max_length=1000, required=False, allow_blank=True, default=""
    )
    status = serializers.ChoiceField(choices=STATUS_CHOICES, required=False)

    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Title cannot be empty.")
        return value


class TaskUpdateSerializer(TaskCreateSerializer):
    """Same fields, but everything is optional for a partial update."""

    title = serializers.CharField(max_length=200, required=False)
