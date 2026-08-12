from rest_framework.views import APIView
from rest_framework import permissions
from rest_framework.response import Response
from apps.common.permissions import IsAdminUser
from apps.users.models import User
from apps.documents.models import Document
from apps.chatbot.models import ChatSession, Message


class AdminDashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]

    def get(self, request):
        return Response({
            "total_users": User.objects.count(),
            "total_documents": Document.objects.count(),
            "total_chats": ChatSession.objects.count(),
            "total_messages": Message.objects.count(),
        })


class ModelManagementView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]

    def get(self, request):
        from django.conf import settings
        return Response({
            "current_model": settings.LLM_MODEL_NAME,
            "ollama_url": settings.OLLAMA_BASE_URL,
            "embedding_model": settings.EMBEDDING_MODEL,
            "temperature": settings.LLM_TEMPERATURE,
            "max_tokens": settings.LLM_MAX_TOKENS,
        })
