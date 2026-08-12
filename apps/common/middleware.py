import time
import logging
import json

logger = logging.getLogger(__name__)


class AuditLogMiddleware:
    AUDIT_METHODS = {"POST", "PUT", "PATCH", "DELETE"}

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if request.method in self.AUDIT_METHODS and hasattr(request, "user") and request.user.is_authenticated:
            self._log_audit(request, response)
        return response

    def _log_audit(self, request, response):
        try:
            from apps.analytics.models import AuditLog
            AuditLog.objects.create(
                user=request.user,
                action=f"{request.method} {request.path}",
                ip_address=self._get_client_ip(request),
                status_code=response.status_code,
                user_agent=request.META.get("HTTP_USER_AGENT", "")[:255],
            )
        except Exception:
            pass

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR", "")


class RequestTimingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.time()
        response = self.get_response(request)
        elapsed = int((time.time() - start) * 1000)
        response["X-Response-Time-Ms"] = str(elapsed)
        return response
