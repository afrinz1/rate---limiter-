
from django.db import models
from django.conf import settings


class RateLimitPolicy(models.Model):

    class Algorithm(models.TextChoices):
        TOKEN_BUCKET = "TOKEN_BUCKET", "Token Bucket"
        SLIDING_WINDOW = "SLIDING_WINDOW", "Sliding Window Counter"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="rate_limit_policy"
    )

    algorithm = models.CharField(
        max_length=20,
        choices=Algorithm.choices,
        default=Algorithm.TOKEN_BUCKET
    )

    # Sliding Window configuration
    request_limit = models.PositiveIntegerField(default=100)
    window_seconds = models.PositiveIntegerField(default=60)

    # Token Bucket configuration
    bucket_capacity = models.PositiveIntegerField(default=10)
    refill_rate = models.FloatField(default=1.0)

    is_active = models.BooleanField(default=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.algorithm}"
