"""
Reference (non-Redis) implementation of the sliding window counter algorithm.

Kept for local experimentation and unit testing without a running Redis.
The gateway's live implementation is RedisSlidingWindowCounter in
policy/services/algorithms/sliding_window.py.
"""

from __future__ import annotations

import time
from typing import Callable

Clock = Callable[[], float]


class SlidingWindowCounter:
    def __init__(
        self,
        limit: int,
        window_seconds: float,
        clock: Clock = time.monotonic
    ) -> None:
        if limit < 1:
            raise ValueError(f"limit must be >= 1, got {limit}")
        if window_seconds <= 0:
            raise ValueError(f"window_seconds must be > 0, got {window_seconds}")

        self.limit = limit
        self.window_seconds = window_seconds
        self._clock = clock
        self._window_index = self._index_of(clock())
        self._current_count = 0
        self._previous_count = 0

    def _index_of(self, now: float) -> int:
        return int(now // self.window_seconds)

    def _advance(self, now: float) -> None:
        index = self._index_of(now)

        if index == self._window_index:
            return

        self._previous_count = (
            self._current_count
            if index == self._window_index + 1
            else 0
        )

        self._current_count = 0
        self._window_index = index

    def estimated_count(self) -> float:
        now = self._clock()
        self._advance(now)

        progress = now / self.window_seconds - self._window_index

        return (
            self._previous_count * (1 - progress)
            + self._current_count
        )

    def allow(self) -> bool:
        if self.estimated_count() + 1 > self.limit:
            return False

        self._current_count += 1
        return True

    def remaining(self) -> int:
        # Whole requests still allowed in the current estimate.
        return max(0, int(self.limit - self.estimated_count()))

    def retry_after(self) -> float:
        now = self._clock()
        self._advance(now)

        estimate = self.estimated_count()

        # Highest estimate that still admits one more request.
        allowed_count = self.limit - 1

        if estimate <= allowed_count:
            return 0.0

        window_end = (self._window_index + 1) * self.window_seconds
        remaining_in_window = max(0.0, window_end - now)
        excess = estimate - allowed_count

        # Within this window the previous-window weight ages out at
        # _previous_count / window_seconds per second.
        if self._previous_count > 0:
            decay_time = excess * self.window_seconds / self._previous_count

            if decay_time <= remaining_in_window:
                return decay_time

        # At the boundary the previous weight is dropped, leaving
        # _current_count, which then decays over the next window at
        # _current_count / window_seconds per second.
        overflow = self._current_count - allowed_count

        if overflow <= 0:
            return remaining_in_window

        return remaining_in_window + overflow * self.window_seconds / self._current_count
