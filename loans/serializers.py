from rest_framework import serializers

from .forms import APPLICATION_FIELDS
from .models import LoanApplication
from .predict import refresh_prediction


class LoanApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoanApplication
        read_only_fields = ("id", "owner", "prediction", "approval_probability", "date_applied")
        fields = (*read_only_fields, *APPLICATION_FIELDS)

    def validate(self, attrs):
        if self.instance is not None and not self.partial:
            missing = {field: "This field is required for a full update." for field in APPLICATION_FIELDS if field not in attrs}
            if missing:
                raise serializers.ValidationError(missing)
        return attrs

    def create(self, validated_data):
        application = LoanApplication(**validated_data)
        refresh_prediction(application)
        application.save()
        return application

    def update(self, instance, validated_data):
        changed = [field for field, value in validated_data.items() if getattr(instance, field) != value]
        for field, value in validated_data.items():
            setattr(instance, field, value)
        refresh_prediction(instance, changed)
        instance.save()
        return instance

