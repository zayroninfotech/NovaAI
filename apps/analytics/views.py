from rest_framework.views import APIView
from rest_framework import permissions
from rest_framework.response import Response
from django.db.models import Count, Sum, Avg
from django.utils import timezone
from datetime import timedelta, date
from apps.common.permissions import IsAdminUser, IsManagerOrAdmin
from .models import AuditLog, DailyStats, TokenUsage
from apps.users.models import User
from apps.chatbot.models import ChatSession, Message
from apps.documents.models import Document


class AnalyticsSummaryView(APIView):
    """Summary for the dashboard page — accessible to all authenticated users."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        user = request.user
        since = timezone.now() - timedelta(days=days)

        # For admins show all, for others show own data
        is_admin = user.role in ["admin", "manager"]
        session_qs = ChatSession.objects.all() if is_admin else ChatSession.objects.filter(user=user)
        message_qs = Message.objects.filter(session__in=session_qs)
        doc_qs = Document.objects.all() if is_admin else Document.objects.filter(uploaded_by=user)

        total_sessions = session_qs.filter(created_at__gte=since).count()
        total_messages = message_qs.filter(created_at__gte=since).count()
        total_documents = doc_qs.count()

        avg_rt = message_qs.filter(
            role="assistant", response_time_ms__gt=0
        ).aggregate(avg=Avg("response_time_ms"))["avg"] or 0

        # Daily message counts for bar chart
        daily = []
        for i in range(min(days, 7)):
            day = date.today() - timedelta(days=(min(days, 7) - 1 - i))
            count = message_qs.filter(
                created_at__date=day, role="user"
            ).count()
            daily.append({"label": day.strftime("%a"), "count": count})

        return Response({
            "total_sessions": total_sessions,
            "total_messages": total_messages,
            "total_documents": total_documents,
            "avg_response_time": round(avg_rt / 1000, 2),
            "daily_messages": daily,
        })


class DashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsManagerOrAdmin]

    def get(self, request):
        now = timezone.now()
        today = now.date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)

        stats = {
            "users": {
                "total": User.objects.count(),
                "active": User.objects.filter(is_active=True).count(),
                "new_this_month": User.objects.filter(created_at__date__gte=month_ago).count(),
                "new_this_week": User.objects.filter(created_at__date__gte=week_ago).count(),
            },
            "chats": {
                "total": ChatSession.objects.count(),
                "active": ChatSession.objects.filter(status="active").count(),
                "this_week": ChatSession.objects.filter(created_at__date__gte=week_ago).count(),
            },
            "messages": {
                "total": Message.objects.count(),
                "this_week": Message.objects.filter(created_at__date__gte=week_ago).count(),
                "avg_tokens": Message.objects.aggregate(avg=Avg("tokens_used"))["avg"] or 0,
                "avg_response_ms": Message.objects.filter(role="assistant").aggregate(
                    avg=Avg("response_time_ms"))["avg"] or 0,
            },
            "documents": {
                "total": Document.objects.count(),
                "completed": Document.objects.filter(status="completed").count(),
                "processing": Document.objects.filter(status="processing").count(),
                "failed": Document.objects.filter(status="failed").count(),
                "total_size_mb": Document.objects.aggregate(
                    total=Sum("file_size_mb"))["total"] or 0,
            },
        }
        return Response(stats)


class UserAnalyticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        try:
            profile = user.profile
            stats = {
                "total_chats": profile.total_chats,
                "total_messages": profile.total_messages,
                "total_tokens_used": profile.total_tokens_used,
                "total_documents": profile.total_documents,
                "storage_used_mb": profile.storage_used_mb,
            }
        except Exception:
            stats = {
                "total_chats": ChatSession.objects.filter(user=user).count(),
                "total_messages": Message.objects.filter(session__user=user).count(),
                "total_documents": Document.objects.filter(uploaded_by=user).count(),
            }
        return Response(stats)


class AuditLogView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]

    def get(self, request):
        logs = AuditLog.objects.select_related("user").order_by("-created_at")[:100]
        data = [
            {
                "id": str(log.id),
                "user": log.user.email if log.user else "Anonymous",
                "action": log.action,
                "ip_address": log.ip_address,
                "status_code": log.status_code,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ]
        return Response(data)


class DailyStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsManagerOrAdmin]

    def get(self, request):
        days = int(request.query_params.get("days", 30))
        stats = DailyStats.objects.order_by("-date")[:days]
        data = [
            {
                "date": s.date.isoformat(),
                "active_users": s.active_users,
                "new_users": s.new_users,
                "total_messages": s.total_messages,
                "total_tokens": s.total_tokens,
                "avg_response_time_ms": s.avg_response_time_ms,
            }
            for s in stats
        ]
        return Response(data)
