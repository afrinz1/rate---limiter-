# clients/serializers.py

from rest_framework import serializers
from .models import APIKey
from django.contrib.auth.models import User


class APIKeySerializer(serializers.ModelSerializer):

    class Meta:
        model = APIKey
        fields = [
            "id",
            "name",
            "prefix",
            "is_active",
            "created_at",
            "expires_at",
        ]
        read_only_fields = [
            "id",
            "prefix",
            "is_active",
            "created_at",
        ]


class UserRegistrationSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class APIKeyCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = APIKey
        fields = ["name"]

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError(
                "API key name cannot be empty."
            )
        return value.strip()

