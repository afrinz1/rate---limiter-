
import threading
import logging
from dataclasses import dataclass

from policy.models import RateLimitPolicy

from .algorithms.token_bucket import RedisTokenBucket
from .algorithms.sliding_window import RedisSlidingWindowCounter


logger = logging.getLogger(__name__)


@dataclass
class RateLimitResult:
    """Outcome of a rate-limit check, ready to map onto response headers."""

    allowed: bool
    limit: int | None = None
    remaining: int | None = None
    retry_after: float | None = None


_limiters = {}
_limiter_lock = threading.Lock()


def get_limiter(policy):

    user_id = policy.user_id

    config = (
        policy.algorithm,
        policy.request_limit,
        policy.window_seconds,
        policy.bucket_capacity,
        policy.refill_rate,
    )

    with _limiter_lock:

        existing = _limiters.get(user_id)

        if existing and existing[0] == config:
            return existing[1]

        if policy.algorithm == RateLimitPolicy.Algorithm.TOKEN_BUCKET:

            redis_key = (
                f"rate_limit:token_bucket:{user_id}:"
                f"{policy.bucket_capacity}:{policy.refill_rate}"
            )

            limiter = RedisTokenBucket(
                capacity=policy.bucket_capacity,
                refill_rate=policy.refill_rate,
                key=redis_key,
            )

        elif policy.algorithm == RateLimitPolicy.Algorithm.SLIDING_WINDOW:

            redis_key = (
                f"rate_limit:sliding_window:{user_id}:"
                f"{policy.request_limit}:{policy.window_seconds}"
            )

            limiter = RedisSlidingWindowCounter(
                limit=policy.request_limit,
                window_seconds=policy.window_seconds,
                key=redis_key,
            )

        else:
            raise ValueError("Unsupported rate-limiting algorithm")

        _limiters[user_id] = (config, limiter)

        return limiter


def _limiter_limit(limiter):

    return limiter.limit if isinstance(
        limiter, RedisSlidingWindowCounter
    ) else limiter.capacity


def check_rate_limit(user) -> RateLimitResult:

    logger.debug("Checking rate limit for user_id=%s", user.id)

    policy = RateLimitPolicy.objects.filter(user=user).first()

    if not policy or not policy.is_active:
        logger.debug("No active policy for user_id=%s", user.id)
        return RateLimitResult(allowed=True)

    limiter = get_limiter(policy)

    limit = _limiter_limit(limiter)

    # Both algorithms now use Redis.
    result = limiter.consume()

    allowed = result["allowed"]
    remaining = result["remaining"]
    retry_after = result["retry_after"]

    logger.info(
        "Rate limit decision: user_id=%s allowed=%s remaining=%s",
        user.id,
        allowed,
        remaining,
    )

    return RateLimitResult(
        allowed=allowed,
        limit=limit,
        remaining=remaining,
        retry_after=retry_after,
    )
