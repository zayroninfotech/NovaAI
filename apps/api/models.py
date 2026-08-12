from django.db import models
from django.conf import settings
import uuid
import secrets


class APIKey(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="api_keys")
    name = models.CharField(max_length=100)
    key = models.CharField(max_length=64, unique=True)
    key_prefix = models.CharField(max_length=8)
    is_active = models.BooleanField(default=True)
    rate_limit_per_hour = models.IntegerField(default=100)
    total_requests = models.IntegerField(default=0)
    last_used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "api_keys"
        ordering = ["-created_at"]

    @classmethod
    def generate_key(cls):
        return secrets.token_urlsafe(48)

    def __str__(self):
        return f"{self.user.email} - {self.name} ({self.key_prefix}...)"
