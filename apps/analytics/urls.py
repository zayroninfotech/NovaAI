from django.urls import path
from .views import AnalyticsSummaryView, DashboardView, UserAnalyticsView, AuditLogView, DailyStatsView

urlpatterns = [
    path("summary/", AnalyticsSummaryView.as_view(), name="analytics-summary"),
    path("dashboard/", DashboardView.as_view(), name="analytics-dashboard"),
    path("me/", UserAnalyticsView.as_view(), name="user-analytics"),
    path("audit-logs/", AuditLogView.as_view(), name="audit-logs"),
    path("daily-stats/", DailyStatsView.as_view(), name="daily-stats"),
]
