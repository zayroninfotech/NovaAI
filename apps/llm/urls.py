from django.urls import path
from .views import AskView, SummarizeView, TranslateView, ExplainView, RewriteView

urlpatterns = [
    path("ask/", AskView.as_view(), name="ai-ask"),
    path("summarize/", SummarizeView.as_view(), name="ai-summarize"),
    path("translate/", TranslateView.as_view(), name="ai-translate"),
    path("explain/", ExplainView.as_view(), name="ai-explain"),
    path("rewrite/", RewriteView.as_view(), name="ai-rewrite"),
]
