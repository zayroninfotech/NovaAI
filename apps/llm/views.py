from rest_framework.views import APIView
from rest_framework.viewsets import ViewSet
from rest_framework import permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from .engine import LLMEngine
import logging

logger = logging.getLogger(__name__)


class AskView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["AI"])
    def post(self, request):
        question = request.data.get("question", "").strip()
        session_id = request.data.get("session_id")
        use_kb = request.data.get("use_knowledge_base", True)
        if not question:
            return Response({"error": "Question is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            engine = LLMEngine()
            result = engine.chat(question=question, use_knowledge_base=use_kb, session_id=session_id)
            return Response(result)
        except Exception as e:
            logger.exception("Ask endpoint error")
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SummarizeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["AI"])
    def post(self, request):
        text = request.data.get("text", "").strip()
        if not text:
            return Response({"error": "Text is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            engine = LLMEngine()
            summary = engine.summarize(text)
            return Response({"summary": summary})
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class TranslateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["AI"])
    def post(self, request):
        text = request.data.get("text", "").strip()
        target_language = request.data.get("target_language", "English")
        if not text:
            return Response({"error": "Text is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            engine = LLMEngine()
            translation = engine.translate(text, target_language)
            return Response({"translation": translation, "target_language": target_language})
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ExplainView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["AI"])
    def post(self, request):
        text = request.data.get("text", "").strip()
        if not text:
            return Response({"error": "Text is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            engine = LLMEngine()
            explanation = engine.explain(text)
            return Response({"explanation": explanation})
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RewriteView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(tags=["AI"])
    def post(self, request):
        text = request.data.get("text", "").strip()
        style = request.data.get("style", "professional")
        if not text:
            return Response({"error": "Text is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            engine = LLMEngine()
            rewritten = engine.rewrite(text, style)
            return Response({"rewritten": rewritten, "style": style})
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
