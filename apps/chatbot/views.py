import time
import json
import logging
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.http import StreamingHttpResponse
from django.utils import timezone
from .models import ChatSession, Message
from .serializers import (
    ChatSessionSerializer, ChatSessionDetailSerializer,
    ChatSessionCreateSerializer, SendMessageSerializer,
    MessageSerializer, MessageFeedbackSerializer,
)
from apps.llm.engine import LLMEngine

logger = logging.getLogger(__name__)


class ChatSessionViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    search_fields = ["title"]
    filterset_fields = ["status", "model_used"]
    ordering_fields = ["created_at", "updated_at"]

    def get_queryset(self):
        return ChatSession.objects.filter(
            user=self.request.user,
            status__in=[ChatSession.Status.ACTIVE, ChatSession.Status.ARCHIVED],
        )

    def get_serializer_class(self):
        if self.action == "create":
            return ChatSessionCreateSerializer
        if self.action == "retrieve":
            return ChatSessionDetailSerializer
        return ChatSessionSerializer

    def perform_destroy(self, instance):
        instance.status = ChatSession.Status.DELETED
        instance.save()

    @action(detail=True, methods=["post"], url_path="rename")
    def rename(self, request, pk=None):
        session = self.get_object()
        title = request.data.get("title", "").strip()
        if not title:
            return Response({"error": "Title is required."}, status=status.HTTP_400_BAD_REQUEST)
        session.title = title
        session.save()
        return Response({"title": session.title})

    @action(detail=True, methods=["post"], url_path="archive")
    def archive(self, request, pk=None):
        session = self.get_object()
        session.status = ChatSession.Status.ARCHIVED
        session.save()
        return Response({"status": "archived"})

    @action(detail=True, methods=["get"], url_path="export")
    def export(self, request, pk=None):
        session = self.get_object()
        messages = session.messages.all()
        export_data = {
            "session_id": str(session.id),
            "title": session.title,
            "model": session.model_used,
            "created_at": session.created_at.isoformat(),
            "messages": [
                {
                    "role": m.role,
                    "content": m.content,
                    "created_at": m.created_at.isoformat(),
                }
                for m in messages
            ],
        }
        return Response(export_data)

    @action(detail=True, methods=["get"], url_path="messages")
    def messages(self, request, pk=None):
        session = self.get_object()
        msgs = session.messages.all()
        serializer = MessageSerializer(msgs, many=True)
        return Response(serializer.data)


class ChatView(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=["post"], url_path="send")
    def send(self, request):
        serializer = SendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        session_id = data.get("session_id")
        if session_id:
            try:
                session = ChatSession.objects.get(id=session_id, user=request.user)
            except ChatSession.DoesNotExist:
                return Response({"error": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        else:
            session = ChatSession.objects.create(
                user=request.user,
                title=data["message"][:50],
                model_used=data.get("model", "deepseek-r1:8b"),
            )

        user_message = Message.objects.create(
            session=session,
            role=Message.Role.USER,
            content=data["message"],
        )

        if data.get("stream"):
            return self._stream_response(request, session, data)
        return self._sync_response(request, session, data, user_message)

    def _sync_response(self, request, session, data, user_message):
        start_time = time.time()
        try:
            engine = LLMEngine()
            history = list(session.messages.exclude(id=user_message.id).values("role", "content"))
            result = engine.chat(
                question=data["message"],
                history=history,
                use_knowledge_base=data.get("use_knowledge_base", True),
                session_id=str(session.id),
            )
            elapsed_ms = int((time.time() - start_time) * 1000)
            ai_message = Message.objects.create(
                session=session,
                role=Message.Role.ASSISTANT,
                content=result["answer"],
                tokens_used=result.get("tokens", 0),
                response_time_ms=elapsed_ms,
                sources=result.get("sources", []),
            )
            session.message_count += 2
            session.total_tokens += result.get("tokens", 0)
            session.save(update_fields=["message_count", "total_tokens", "updated_at"])

            return Response({
                "session_id": str(session.id),
                "session_title": session.title,
                "message": MessageSerializer(ai_message).data,
                "sources": result.get("sources", []),
            })
        except Exception as e:
            logger.exception("LLM error during chat")
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _stream_response(self, request, session, data):
        def event_stream():
            try:
                engine = LLMEngine()
                all_msgs = list(session.messages.values("role", "content"))
                history = all_msgs[:-1] if len(all_msgs) > 1 else []
                full_response = ""
                for chunk in engine.stream_chat(
                    question=data["message"],
                    history=history,
                    use_knowledge_base=data.get("use_knowledge_base", True),
                ):
                    full_response += chunk
                    yield f"data: {json.dumps({'chunk': chunk})}\n\n"

                ai_message = Message.objects.create(
                    session=session,
                    role=Message.Role.ASSISTANT,
                    content=full_response,
                )
                session.message_count += 2
                session.save(update_fields=["message_count", "updated_at"])
                yield f"data: {json.dumps({'done': True, 'session_id': str(session.id), 'session_title': session.title})}\n\n"
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"

        response = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response


class MessageViewSet(viewsets.ViewSet):
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=True, methods=["post"], url_path="feedback")
    def feedback(self, request, pk=None):
        try:
            message = Message.objects.get(id=pk, session__user=request.user)
        except Message.DoesNotExist:
            return Response({"error": "Message not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = MessageFeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message.feedback = serializer.validated_data["feedback"]
        message.save()
        return Response({"feedback": message.feedback})
