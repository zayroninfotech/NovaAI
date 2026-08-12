from rest_framework import serializers
from .models import User, UserProfile


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ["total_chats", "total_messages", "total_tokens_used",
                  "total_documents", "storage_used_mb"]


class UserSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = [
            "id", "email", "first_name", "last_name", "full_name",
            "role", "avatar", "organization", "department", "bio",
            "phone", "is_active", "is_email_verified", "last_active",
            "preferences", "created_at", "updated_at", "profile",
        ]
        read_only_fields = ["id", "email", "role", "is_active", "is_email_verified",
                            "last_active", "created_at", "updated_at"]


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "avatar", "organization",
                  "department", "bio", "phone", "preferences"]


class AdminUserSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = User
        fields = "__all__"
        read_only_fields = ["id", "password", "created_at", "updated_at"]
