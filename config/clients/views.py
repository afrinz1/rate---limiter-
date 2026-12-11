# clients/views.py

from rest_framework import generics, permissions
from .models import APIKey
from .serializer import APIKeySerializer,UserRegistrationSerializer,APIKeyCreateSerializer
from django.contrib.auth.models import User
from .services.api_key import create_api_key
from rest_framework.views import Response , APIView

class APIKeyListView(generics.ListAPIView):

    serializer_class = APIKeySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):

        return APIKey.objects.filter(user=self.request.user)  #this because on user must not see another users api 

class UserRegistrationView(generics.CreateAPIView):

    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [permissions.AllowAny]

class APIKeyCreateView(generics.CreateAPIView):

    serializer_class = APIKeyCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = create_api_key(
            user=request.user,
            name=serializer.validated_data["name"]
        )

        api_key = result["api_key"]

        return Response({
            "id": api_key.id,
            "name": api_key.name,
            "api_key": result["raw_key"],
            "prefix": api_key.prefix,
            "created_at": api_key.created_at,
        }, status=201)


from .authentication import APIKeyAuthentication
from rest_framework.permissions import IsAuthenticated


class APIKeyTestView(APIView):

    authentication_classes = [APIKeyAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):

        return Response({
            "message": "API key authenticated successfully!",
            "user": request.user.username,
            "api_key_name": request.auth.name,
        })