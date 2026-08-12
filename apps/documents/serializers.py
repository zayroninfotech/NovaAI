from rest_framework import serializers
from django.conf import settings
import os
from .models import Document, DocumentChunk


class DocumentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.SerializerMethodField()
    filename = serializers.ReadOnlyField()

    class Meta:
        model = Document
        fields = [
            "id", "title", "description", "file", "file_type", "file_size_mb",
            "status", "page_count", "chunk_count", "tags", "category",
            "is_public", "created_at", "updated_at", "processed_at",
            "uploaded_by_name", "filename",
        ]
        read_only_fields = ["id", "file_type", "file_size_mb", "status", "page_count",
                            "chunk_count", "created_at", "updated_at", "processed_at"]

    def get_uploaded_by_name(self, obj):
        return obj.uploaded_by.full_name


class DocumentUploadSerializer(serializers.ModelSerializer):
    file = serializers.FileField()

    class Meta:
        model = Document
        fields = ["file", "title", "description", "tags", "category", "is_public"]

    def validate_file(self, value):
        max_size = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File size exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit."
            )
        ext = os.path.splitext(value.name)[1].lstrip(".").lower()
        if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
            raise serializers.ValidationError(
                f"File type .{ext} is not allowed. Allowed: {', '.join(settings.ALLOWED_UPLOAD_EXTENSIONS)}"
            )
        return value

    def create(self, validated_data):
        file = validated_data["file"]
        ext = os.path.splitext(file.name)[1].lstrip(".").lower()
        size_mb = file.size / (1024 * 1024)
        if not validated_data.get("title"):
            validated_data["title"] = file.name
        validated_data["file_type"] = ext
        validated_data["file_size_mb"] = round(size_mb, 2)
        validated_data["uploaded_by"] = self.context["request"].user
        return super().create(validated_data)


class DocumentChunkSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentChunk
        fields = ["id", "chunk_index", "content", "page_number", "created_at"]
