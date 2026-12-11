from django.db import models
from django.contrib.auth.models import User


class APIKey(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="api_keys"
    )

    name = models.CharField(max_length=100)

    key_hash = models.CharField(
        max_length=255,
        unique=True
    )

    prefix = models.CharField(max_length=12)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    expires_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.name} - {self.user.username}"