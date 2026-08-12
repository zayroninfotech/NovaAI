from django.db import models
from django.conf import settings
import uuid


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                             null=True, blank=True, related_name="audit_logs")
    action = models.CharField(max_length=255)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    status_code = models.IntegerField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    extra_data = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_logs"
        ordering = ["-created_at"]


class DailyStats(models.Model):
    date = models.DateField(unique=True)
    active_users = models.IntegerField(default=0)
    new_users = models.IntegerField(default=0)
    total_messages = models.IntegerField(default=0)
    total_tokens = models.IntegerField(default=0)
    total_documents_uploaded = models.IntegerField(default=0)
    avg_response_time_ms = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "daily_stats"
        ordering = ["-date"]


class TokenUsage(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="token_usage")
    model = models.CharField(max_length=100)
    tokens_used = models.IntegerField(default=0)
    date = models.DateField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "token_usage"
        ordering = ["-created_at"]
