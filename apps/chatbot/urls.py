from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ChatSessionViewSet, ChatView, MessageViewSet

router = DefaultRouter()
router.register("sessions", ChatSessionViewSet, basename="chat-sessions")
router.register("", ChatView, basename="chat")
router.register("messages", MessageViewSet, basename="messages")

urlpatterns = [
    path("", include(router.urls)),
]
