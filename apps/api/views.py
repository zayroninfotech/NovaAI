from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import serializers
from django.utils import timezone
from .models import APIKey


class APIKeySerializer(serializers.ModelSerializer):
    key_display = serializers.SerializerMethodField()

    class Meta:
        model = APIKey
        fields = ["id", "name", "key_prefix", "key_display", "is_active",
                  "rate_limit_per_hour", "total_requests", "last_used_at",
                  "expires_at", "created_at"]

    def get_key_display(self, obj):
        return f"{obj.key_prefix}{'*' * 32}"


class APIKeyCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = APIKey
        fields = ["name", "rate_limit_per_hour", "expires_at"]

    def create(self, validated_data):
        raw_key = APIKey.generate_key()
        validated_data["user"] = self.context["request"].user
        validated_data["key"] = raw_key
        validated_data["key_prefix"] = raw_key[:8]
        instance = super().create(validated_data)
        instance._raw_key = raw_key
        return instance


class APIKeyViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return APIKey.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return APIKeyCreateSerializer
        return APIKeySerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        return Response({
            "id": str(instance.id),
            "name": instance.name,
            "key": instance._raw_key,
            "message": "Save this key — it will not be shown again.",
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def revoke(self, request, pk=None):
        key = self.get_object()
        key.is_active = False
        key.save()
        return Response({"message": "API key revoked."})
