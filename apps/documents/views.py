from rest_framework import viewsets, permissions, status, parsers
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from .models import Document
from .serializers import DocumentSerializer, DocumentUploadSerializer, DocumentChunkSerializer
from .tasks import process_document
import logging

logger = logging.getLogger(__name__)


class DocumentViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]
    search_fields = ["title", "description", "tags", "category"]
    filterset_fields = ["status", "file_type", "category", "is_public"]
    ordering_fields = ["created_at", "file_size_mb", "title"]

    def get_queryset(self):
        user = self.request.user
        from apps.users.models import User
        if user.role == User.Role.ADMIN:
            return Document.objects.all()
        return Document.objects.filter(uploaded_by=user)

    def get_serializer_class(self):
        if self.action == "create":
            return DocumentUploadSerializer
        return DocumentSerializer

    def perform_create(self, serializer):
        doc = serializer.save()
        # Run synchronously if Celery/Redis not available, else use queue
        try:
            process_document.delay(str(doc.id))
            logger.info(f"Document queued for processing: {doc.title}")
        except Exception:
            # Celery not running — process inline
            import threading
            t = threading.Thread(target=process_document, args=(str(doc.id),), daemon=True)
            t.start()
            logger.info(f"Document processing started in thread: {doc.title}")

    def perform_destroy(self, instance):
        instance.file.delete(save=False)
        instance.delete()

    @action(detail=True, methods=["post"], url_path="reprocess")
    def reprocess(self, request, pk=None):
        doc = self.get_object()
        doc.chunks.all().delete()
        doc.status = Document.Status.PENDING
        doc.save(update_fields=["status"])
        process_document.delay(str(doc.id))
        return Response({"message": "Reprocessing started."})

    @action(detail=True, methods=["get"], url_path="chunks")
    def chunks(self, request, pk=None):
        doc = self.get_object()
        serializer = DocumentChunkSerializer(doc.chunks.all(), many=True)
        return Response(serializer.data)
