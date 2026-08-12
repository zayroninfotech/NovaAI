from django.urls import path
from .views import AdminDashboardView, ModelManagementView

urlpatterns = [
    path("dashboard/", AdminDashboardView.as_view(), name="admin-dashboard"),
    path("model/", ModelManagementView.as_view(), name="model-management"),
    path("models/", ModelManagementView.as_view(), name="model-management-alt"),
]
