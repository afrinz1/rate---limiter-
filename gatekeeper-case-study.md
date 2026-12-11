# Designing a Distributed Rate Limiter

**Type:** System design / Backend engineering
**Timeline:** December 2026
**Role:** Solo — design, backend, infrastructure
**Stack:** Django + DRF, PostgreSQL, Redis (atomic Lua scripts), SimpleJWT

---

## Overview

Gatekeeper is an API gateway that enforces per-client rate limits before a
request reaches application code. It stops a single misbehaving client — a
runaway loop, a scraper, or abuse — from consuming capacity the other clients
depend on.

Clients authenticate with an API key and get their rate-limit status back in
every response. The design goal was to make the limit decision **atomic and
shared**: correct under concurrent traffic and consistent across workers.

---

## Requirements

- API key authentication via `X-API-KEY`, with JWT login for the dashboard.
- A per-client rate-limit policy, choosing one of two algorithms.
- Rate-limit status returned as response headers; `429` when exceeded.
- Atomic, shared state (no race between read and write).
- Low latency — one Redis round-trip on the hot path.
- Idle state expires; a missing or inactive policy never breaks a request.

---

## Architecture

- **`clients` app** — users, JWT login, API key issue / hashing / auth.
- **`policy` app** — rate-limit policy, limiter service, the two algorithms.
- **PostgreSQL** — durable data: users, API keys, policies.
- **Redis** — ephemeral limiter counters, updated by atomic Lua scripts.

![Gatekeeper architecture](images/gatekeeper-architecture.png)
*Figure 1 — client → API key auth → policy service → Redis Lua → response.*

**Request flow**

1. Request arrives with an API key.
2. Auth resolves the key to a user (invalid/missing → `401`).
3. The policy for that user is loaded. Missing or inactive → allow, no headers.
4. The limiter runs one atomic Lua script in Redis: read → refill → decide →
   write.
5. The result becomes response headers and a `200` or `429`.

---

## Data model

**PostgreSQL (durable)**

- **User** — the account.
- **APIKey** — `key_hash` (SHA-256), `prefix`, `is_active`, `expires_at`. The raw
  key is never stored.
- **RateLimitPolicy** — algorithm, its parameters, `is_active`.

**Redis (ephemeral)**

- One key per client + policy, holding the limiter's small state. Every key
  carries a TTL, so idle clients leave nothing behind.

Policy is read rarely and must be durable, so it lives in Postgres. Limiter
state is written on every request, is worthless seconds later, and must be
shared and atomic — which is what Redis is for.

---

## Algorithms

**Token Bucket** — a bucket holds up to `capacity` tokens and refills at
`refill_rate` per second. Each request takes a token; an empty bucket is
rejected. Allows short bursts while enforcing a steady average rate.

**Sliding Window Counter** — tracks the count in the current and previous
windows and weights the previous one by how far the current window has advanced.
Smooths the boundary spike a plain fixed window allows, using constant memory
(two counters) rather than storing individual requests.

---

## API

Requests use `Authorization: Bearer <jwt>`, except the rate-limited endpoint,
which uses `X-API-KEY`.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/api/clients/register/` | Create a user |
| POST | `/api/clients/login/` | Obtain JWT |
| GET / POST | `/api/clients/keys/` | List / create API keys |
| GET | `/api/policy/test-rate-limit/` | Rate-limited endpoint |

Rate-limited responses include:

```
X-RateLimit-Limit: 20
X-RateLimit-Remaining: 7
Retry-After: 2          # only on 429
```

Status codes: `200` allowed · `401` bad key · `429` limited.

---

## Experiments

Tested with **Locust** against a live Django + Redis backend, same API key for
both algorithms under concurrent traffic.

![Locust results — sliding window, ~20 req/s, 1s window, limit 20](images/locust-sliding-window.png)
*Figure 2 — Load test at ~20 requests/sec (sliding window, 1-second window,
limit 20 requests). Request rate stays under 20/s.*

### Results

| Metric | Token Bucket | Sliding Window |
| --- | --- | --- |
| Experiment 1 — successful | 159 | 125 |
| Experiment 2 — successful | 558 | 908 |
| Experiment 1 — rejected | 11,450 | 11,062 |
| Experiment 2 — rejected | 10,971 | 9,237 |

### Configurations

- **Token Bucket** — capacity raised from 100 to 500; refill rate fixed at
  1 token/sec.
- **Sliding Window** — request limit raised from 100 to 500; window fixed at
  60 seconds.

### What the results show

- Raising token bucket capacity admits a larger burst — successful requests rose
  from 159 to 558.
- Raising the sliding window limit admits more traffic within the estimated
  window — successful requests rose from 125 to 908.
- Redis Lua scripts keep the limit state atomic and shared, so concurrent
  requests never over-admit.
- The `429` responses confirm excess traffic is being rejected rather than
  passed through.

---

## What's next

- Enforce limits globally (DRF throttle or middleware) instead of one endpoint.
- Add a `Retry-After` for the sliding window path.
- Make the Redis failure mode explicit (fail-open vs fail-closed).
- Export per-client usage metrics for a dashboard.
- Add a test suite and move secrets / `DEBUG` to environment config.
