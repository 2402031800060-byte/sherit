from __future__ import annotations
from datetime import datetime
from typing import Any

from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework import serializers

from .models import ProviderProfile, Review, ServiceCategory, ServiceRequest, ServiceTask


class ServiceCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceCategory
        fields = ["id", "name", "icon", "description"]


class ServiceTaskSerializer(serializers.ModelSerializer):
    category = ServiceCategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=ServiceCategory.objects.all(), source="category", write_only=True
    )

    class Meta:
        model = ServiceTask
        fields = [
            "id",
            "category",
            "category_id",
            "title",
            "description",
            "base_price",
            "estimated_duration_minutes",
            "is_active",
        ]


class ProviderProfileSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source="user.username", read_only=True)
    tasks = ServiceTaskSerializer(many=True, read_only=True)
    phone = serializers.SerializerMethodField()

    class Meta:
        model = ProviderProfile
        fields = [
            "id",
            "user_username",
            "bio",
            "tasks",
            "rating",
            "jobs_completed",
            "is_verified",
            "phone",
            "latitude",
            "longitude",
        ]

    def get_phone(self, obj: ProviderProfile) -> str | None:
        # Only reveal phone if context explicitly allows it (e.g., assigned request detail)
        show_phone = self.context.get("show_phone", False)
        return obj.phone if show_phone else None


class ServiceRequestSerializer(serializers.ModelSerializer):
    requester_username = serializers.CharField(source="requester.username", read_only=True)
    task = ServiceTaskSerializer(read_only=True)
    task_id = serializers.PrimaryKeyRelatedField(queryset=ServiceTask.objects.all(), source="task", write_only=True)
    provider = ProviderProfileSerializer(read_only=True)

    class Meta:
        model = ServiceRequest
        fields = [
            "id",
            "requester_username",
            "task",
            "task_id",
            "address",
            "scheduled_time",
            "status",
            "provider",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ("status", "created_at", "updated_at")

    def validate_scheduled_time(self, value: datetime) -> datetime:
        if value < timezone.now():
            raise serializers.ValidationError("scheduled_time must be in the future")
        return value

    def create(self, validated_data: dict[str, Any]) -> ServiceRequest:
        request = self.context["request"]
        return ServiceRequest.objects.create(requester=request.user, **validated_data)


class ReviewSerializer(serializers.ModelSerializer):
    provider = ProviderProfileSerializer(read_only=True)
    request_id = serializers.PrimaryKeyRelatedField(
        queryset=ServiceRequest.objects.all(), source="request", write_only=True
    )

    class Meta:
        model = Review
        fields = ["id", "request_id", "provider", "rating", "comment", "created_at"]
        read_only_fields = ("created_at", "provider")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        service_request: ServiceRequest = attrs["request"]
        if service_request.status != ServiceRequest.STATUS_COMPLETED:
            raise serializers.ValidationError("Cannot review until request is completed")
        if service_request.provider is None:
            raise serializers.ValidationError("Request has no provider assigned")
        return attrs

    def create(self, validated_data: dict[str, Any]) -> Review:
        service_request: ServiceRequest = validated_data["request"]
        validated_data["provider"] = service_request.provider
        return super().create(validated_data)


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField()
    email = serializers.EmailField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)
    role = serializers.ChoiceField(choices=[("user", "user"), ("provider", "provider")], default="user")

    def create(self, validated_data: dict[str, Any]) -> dict[str, Any]:
        role = validated_data.pop("role", "user")
        user = User.objects.create_user(**validated_data)
        if role == "provider":
            ProviderProfile.objects.create(user=user)
        return {"user": user, "role": role}
