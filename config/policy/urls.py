from django.urls import path
from .views import RateLimitTestView

urlpatterns = [
    path("test-rate-limit/", RateLimitTestView.as_view()),
]