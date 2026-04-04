# app/middleware/rate_limiter.py
"""
Redis-backed rate limiter using a fixed 60-second window per IP.

Algorithm:
  - Key: "rl:<ip>:<window>" where window = unix_timestamp // 60
  - INCR the key, set EXPIRE=60 on first hit
  - If count > max_requests → 429

This is safe across multiple Render instances because all share one Redis.

Fallback: if Redis is unreachable, falls back to in-memory limiting so local
development without Redis still works. A warning is logged on first fallback.
"""

import os
import time
import logging
from collections import defaultdict
from fastapi import Request, HTTPException, status

logger = logging.getLogger(__name__)

REDIS_URL = os.getenv("REDIS_URL")  # e.g. redis://default:pass@host:6379

# ── Redis client (lazy init) ───────────────────────────────────────────────────
_redis = None
_redis_warned = False

def _get_redis():
    global _redis, _redis_warned
    if _redis is not None:
        return _redis
    if not REDIS_URL:
        return None
    try:
        import redis
        client = redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=2)
        client.ping()
        _redis = client
        logger.info("Rate limiter: connected to Redis")
        return _redis
    except Exception as e:
        if not _redis_warned:
            logger.warning(f"Rate limiter: Redis unavailable ({e}), falling back to in-memory")
            _redis_warned = True
        return None


# ── In-memory fallback ─────────────────────────────────────────────────────────
_memory: dict[str, list] = defaultdict(list)


class RateLimiter:

    async def check_rate_limit(self, request: Request, max_requests: int = 10):
        """
        Raise HTTP 429 if the client IP exceeds max_requests in the current
        60-second window.
        """
        ip = request.client.host
        r = _get_redis()

        if r is not None:
            self._check_redis(r, ip, max_requests)
        else:
            self._check_memory(ip, max_requests)

    def _check_redis(self, r, ip: str, max_requests: int):
        window = int(time.time()) // 60
        key = f"rl:{ip}:{window}"
        try:
            count = r.incr(key)
            if count == 1:
                r.expire(key, 60)
            if count > max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Rate limit exceeded. Max {max_requests} requests per minute.",
                )
        except HTTPException:
            raise
        except Exception as e:
            # Redis error mid-request — fall back to memory for this call
            logger.warning(f"Rate limiter: Redis error ({e}), using memory fallback")
            self._check_memory(ip, max_requests)

    def _check_memory(self, ip: str, max_requests: int):
        now = time.time()
        cutoff = now - 60
        _memory[ip] = [t for t in _memory[ip] if t > cutoff]
        if len(_memory[ip]) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Max {max_requests} requests per minute.",
            )
        _memory[ip].append(now)


rate_limiter = RateLimiter()
