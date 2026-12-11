from __future__ import annotations

from config.core.redis_client import redis_client


SLIDING_WINDOW_SCRIPT = """
local key = KEYS[1]

local limit = tonumber(ARGV[1])
local window = tonumber(ARGV[2])

-- Get shared time from Redis.
local time = redis.call('TIME')
local now = tonumber(time[1]) + tonumber(time[2]) / 1000000

-- Calculate current fixed-window index.
local current_index = math.floor(now / window)

-- Retrieve previous state.
local state = redis.call(
    'HMGET',
    key,
    'window_index',
    'current_count',
    'previous_count'
)

local stored_index = tonumber(state[1])
local current_count = tonumber(state[2]) or 0
local previous_count = tonumber(state[3]) or 0

-- Initialize or advance the window.
if not stored_index then

    stored_index = current_index
    current_count = 0
    previous_count = 0

elseif current_index > stored_index then

    if current_index == stored_index + 1 then
        previous_count = current_count
    else
        previous_count = 0
    end

    current_count = 0
    stored_index = current_index

end

-- Calculate progress through the current window.
local progress = (now / window) - current_index

-- Estimate requests in the rolling window.
local estimated_count =
    previous_count * (1 - progress) + current_count

-- Check whether another request is allowed.
local allowed = 0

if estimated_count + 1 <= limit then
    current_count = current_count + 1
    allowed = 1
end

-- Calculate remaining requests.
estimated_count =
    previous_count * (1 - progress) + current_count

local remaining = math.max(
    0,
    math.floor(limit - estimated_count)
)

-- Save updated state.
redis.call(
    'HSET',
    key,
    'window_index', stored_index,
    'current_count', current_count,
    'previous_count', previous_count
)

-- Remove inactive state after two windows.
redis.call('PEXPIRE', key, window * 2000)

return {
    allowed,
    remaining
}
"""


class RedisSlidingWindowCounter:

    def __init__(
        self,
        limit: int,
        window_seconds: int,
        key: str
    ):
        if limit < 1:
            raise ValueError("limit must be >= 1")

        if window_seconds <= 0:
            raise ValueError("window_seconds must be > 0")

        self.limit = limit
        self.window_seconds = window_seconds
        self.key = key

    def consume(self):

        result = redis_client.eval(
            SLIDING_WINDOW_SCRIPT,
            1,
            self.key,
            self.limit,
            self.window_seconds
        )

        allowed, remaining = result

        return {
            "allowed": bool(allowed),
            "remaining": int(remaining),
            "retry_after": None
        }
