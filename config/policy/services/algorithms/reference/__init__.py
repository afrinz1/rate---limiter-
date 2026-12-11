"""
Reference implementations of the rate-limiting algorithms.

These pure-Python classes hold limiter state in process memory. They exist
for local experimentation and unit testing (a fake clock is trivial to
inject), and are NOT used by the live gateway.

The gateway enforces limits with the Redis-backed variants in
policy/services/algorithms/, which run the same logic as atomic Lua scripts
so state is shared across workers and survives restarts.
"""
