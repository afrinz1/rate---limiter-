from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from .views import APIKeyListView, UserRegistrationView,APIKeyCreateView,APIKeyTestView

urlpatterns = [
    path("register/", UserRegistrationView.as_view(), name="register"),

    path("login/", TokenObtainPairView.as_view(), name="token_obtain_pair"),

    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),

    path("keys/", APIKeyListView.as_view(), name="api-key-list"),

    path("keys/create/", APIKeyCreateView.as_view(), name="api-key-create"),

    path("test-auth/", APIKeyTestView.as_view()),
]