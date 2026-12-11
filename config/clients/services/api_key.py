import secrets
import hashlib


def generate_api_key():

    raw_key = secrets.token_urlsafe(32)

    key_hash = hashlib.sha256(
        raw_key.encode()
    ).hexdigest()

    prefix = raw_key[:8]

    return {
        "raw_key": raw_key,
        "key_hash": key_hash,
        "prefix": prefix,
    }

from clients.models import APIKey


def create_api_key(user, name):

    generated = generate_api_key()

    api_key = APIKey.objects.create(
        user=user,
        name=name,
        key_hash=generated["key_hash"],
        prefix=generated["prefix"],
    )

    return {
        "api_key": api_key,
        "raw_key": generated["raw_key"],
    }

from django.utils import timezone
from clients.models import APIKey

def verify_api_key(raw_key):

    key_hash = hashlib.sha256(
        raw_key.encode()
    ).hexdigest()

    api_key = APIKey.objects.filter(
        key_hash=key_hash,
        is_active=True
    ).select_related("user").first()

    if not api_key:
        return None

    if api_key.expires_at and api_key.expires_at <= timezone.now():
        return None

    return api_key