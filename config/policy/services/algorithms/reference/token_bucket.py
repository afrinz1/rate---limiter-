"""
Reference (non-Redis) implementation of the token bucket algorithm.

Kept for local experimentation and unit testing without a running Redis.
The gateway's live implementation is RedisTokenBucket in
policy/services/algorithms/token_bucket.py.
"""

from __future__ import annotations

import time
from typing import Callable

Clock = Callable[[], float]


class TokenBucket:
    def __init__(
        self,
        capacity: int,
        refill_rate: float,
        clock: Clock = time.monotonic
    ) -> None:
        if capacity < 1:
            raise ValueError(f"capacity must be >= 1, got {capacity}")
        if refill_rate <= 0:
            raise ValueError(f"refill_rate must be > 0, got {refill_rate}")

        self.capacity = capacity
        self.refill_rate = refill_rate
        self._clock = clock
        self._tokens = float(capacity)
        self._last_refill = clock()

    def _refill(self) -> None:
        now = self._clock()
        elapsed = now - self._last_refill

        self._tokens = min(
            self.capacity,
            self._tokens + elapsed * self.refill_rate
        )

        self._last_refill = now

    def allow(self) -> bool:
        self._refill()

        if self._tokens >= 1:
            self._tokens -= 1
            return True

        return False

    def remaining(self) -> int:
        self._refill()

        # Whole tokens available; a partial refill cannot serve a request.
        return int(self._tokens)

    def retry_after(self) -> float:
        self._refill()
        missing = 1 - self._tokens

        return max(0.0, missing / self.refill_rate)
