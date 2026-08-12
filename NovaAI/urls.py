from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView


urlpatterns = [

    # ─────────────────────────────────────────
    # HTML Pages (Frontend)
    # ─────────────────────────────────────────
    path("", TemplateView.as_view(template_name="home.html"), name="home"),
    path("register/", TemplateView.as_view(template_name="register.html"), name="register"),
    path("login/", TemplateView.as_view(template_name="login.html"), name="login"),
    path("chat/", TemplateView.as_view(template_name="chat.html"), name="chat"),
    path("documents/", TemplateView.as_view(template_name="documents.html"), name="documents"),
    path("profile/", TemplateView.as_view(template_name="profile.html"), name="profile"),
    path("dashboard/", TemplateView.as_view(template_name="dashboard.html"), name="dashboard"),
    path("admin-panel/", TemplateView.as_view(template_name="admin_panel.html"), name="admin-panel"),

    # ─────────────────────────────────────────
    # Django Admin
    # ─────────────────────────────────────────
    path("admin/", admin.site.urls),

    # ─────────────────────────────────────────
    # REST APIs
    # ─────────────────────────────────────────
    path("api/", include("apps.authentication.urls")),
    path("api/users/", include("apps.users.urls")),
    path("api/chat/", include("apps.chatbot.urls")),
    path("api/documents/", include("apps.documents.urls")),
    path("api/ai/", include("apps.llm.urls")),
    path("api/analytics/", include("apps.analytics.urls")),
    path("api/admin-panel/", include("apps.adminpanel.urls")),
    path("api/notifications/", include("apps.notifications.urls")),
    path("api/keys/", include("apps.api.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
