from __future__ import annotations

from config.core.redis_client import redis_client


TOKEN_BUCKET_SCRIPT = """
local key = KEYS[1]

local capacity = tonumber(ARGV[1])
local refill_rate = tonumber(ARGV[2])

-- Get the current time from Redis itself.
local time = redis.call('TIME')
local now = tonumber(time[1]) + tonumber(time[2]) / 1000000

-- Read existing bucket state.
local state = redis.call('HMGET', key, 'tokens', 'last_refill')

local tokens = tonumber(state[1]) or capacity
local last_refill = tonumber(state[2]) or now

-- Refill tokens based on elapsed time.
local elapsed = math.max(0, now - last_refill)

tokens = math.min(
    capacity,
    tokens + elapsed * refill_rate
)

-- Check and consume a token.
local allowed = 0
local retry_after = 0

if tokens >= 1 then
    tokens = tokens - 1
    allowed = 1
else
    retry_after = (1 - tokens) / refill_rate
end

-- Save updated state.
redis.call(
    'HSET',
    key,
    'tokens', tokens,
    'last_refill', now
)

-- Expire idle bucket state after enough time to refill fully.
local ttl = math.ceil((capacity / refill_rate) * 1000)
redis.call('PEXPIRE', key, ttl)

return {
    allowed,
    math.floor(tokens),
    retry_after
}
"""


class RedisTokenBucket:

    def __init__(
        self,
        capacity: int,
        refill_rate: float,
        key: str
    ):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")

        if refill_rate <= 0:
            raise ValueError("refill_rate must be > 0")

        self.capacity = capacity
        self.refill_rate = refill_rate
        self.key = key

    def consume(self):
        result = redis_client.eval(
            TOKEN_BUCKET_SCRIPT,
            1,
            self.key,
            self.capacity,
            self.refill_rate
        )

        allowed, remaining, retry_after = result

        return {
            "allowed": bool(allowed),
            "remaining": int(remaining),
            "retry_after": float(retry_after)
        }
