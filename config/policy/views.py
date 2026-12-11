import math

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from clients.authentication import APIKeyAuthentication
from policy.services.rate_limiter import check_rate_limit


class RateLimitTestView(APIView):

    authentication_classes = [APIKeyAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        result = check_rate_limit(request.user)

        headers = {}

        if result.limit is not None:
            headers["X-RateLimit-Limit"] = str(result.limit)

        if result.remaining is not None:
            headers["X-RateLimit-Remaining"] = str(result.remaining)

        if not result.allowed:
            if result.retry_after is not None:
                # Retry-After is whole seconds; round up so the client
                # never retries before capacity is actually available.
                headers["Retry-After"] = str(math.ceil(result.retry_after))

            return Response(
                {"error": "Rate limit exceeded"},
                status=429,
                headers=headers,
            )

        return Response(
            {
                "message": "Request successful!",
                "user": request.user.username,
            },
            headers=headers,
        )