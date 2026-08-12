from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.viewsets import ModelViewSet
from django.utils import timezone
from .models import User
from .serializers import UserSerializer, UserUpdateSerializer, AdminUserSerializer
from apps.common.permissions import IsAdminUser


class CurrentUserView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def get_serializer_class(self):
        if self.request.method in ["PUT", "PATCH"]:
            return UserUpdateSerializer
        return UserSerializer

    def update(self, request, *args, **kwargs):
        kwargs["partial"] = True
        return super().update(request, *args, **kwargs)


class UserViewSet(ModelViewSet):
    queryset = User.objects.select_related("profile").all()
    permission_classes = [permissions.IsAuthenticated, IsAdminUser]
    search_fields = ["email", "first_name", "last_name", "organization"]
    filterset_fields = ["role", "is_active", "is_email_verified"]
    ordering_fields = ["created_at", "last_active", "email"]

    def get_serializer_class(self):
        if self.action in ["list", "retrieve"]:
            return AdminUserSerializer
        return AdminUserSerializer

    @action(detail=True, methods=["post"])
    def deactivate(self, request, pk=None):
        user = self.get_object()
        user.is_active = False
        user.save()
        return Response({"detail": "User deactivated."})

    @action(detail=True, methods=["post"])
    def activate(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save()
        return Response({"detail": "User activated."})

    @action(detail=True, methods=["post"])
    def change_role(self, request, pk=None):
        user = self.get_object()
        role = request.data.get("role")
        if role not in [r.value for r in User.Role]:
            return Response({"error": "Invalid role."}, status=status.HTTP_400_BAD_REQUEST)
        user.role = role
        user.save()
        return Response({"detail": f"Role updated to {role}."})
