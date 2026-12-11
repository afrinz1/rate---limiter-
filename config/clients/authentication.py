from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .services.api_key import verify_api_key


class APIKeyAuthentication(BaseAuthentication):

    def authenticate(self, request):

        raw_key = request.headers.get("X-API-KEY")

        if not raw_key:
            return None

        api_key = verify_api_key(raw_key)

        if not api_key:
            raise AuthenticationFailed("Invalid or expired API key.")

        return (api_key.user, api_key)