
import time
from ipaddress import ip_network, ip_address
from typing import Tuple
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.status import HTTP_429_TOO_MANY_REQUESTS
from app.config import settings
import structlog

log = structlog.get_logger()

try:
    from redis.asyncio import Redis  # redis>=4.2
except Exception:  # pragma: no cover
    from redis import Redis  # type: ignore

_redis_client = None

def get_redis():
    global _redis_client
    if _redis_client is None:
        try:
            _redis_client = Redis.from_url(settings.RATE_LIMIT_REDIS_URL, encoding="utf-8", decode_responses=True)
        except Exception as e:
            log.warning("rate_limit_redis_connect_failed", error=str(e))
            _redis_client = None
    return _redis_client

def parse_rate(s: str) -> Tuple[int, int]:
    try:
        num, unit = s.split("/", 1)
        num = int(num.strip())
        unit = unit.strip().lower()
    except Exception:
        return 100, 60
    if unit in ("s", "sec", "second", "seconds"):
        return num, 1
    if unit in ("m", "min", "minute", "minutes"):
        return num, 60
    if unit in ("h", "hour", "hours"):
        return num, 3600
    return num, 60

def ip_in_whitelist(ip: str) -> bool:
    if not settings.whitelist:
        return False
    try:
        addr = ip_address(ip)
    except Exception:
        return False
    for net in settings.whitelist:
        try:
            if addr in ip_network(net, strict=False):
                return True
        except ValueError:
            continue
    return False

class RateLimitAndWhitelistMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.limit, self.window = parse_rate(settings.RATE_LIMIT_DEFAULT)

    async def dispatch(self, request: Request, call_next):
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)

        client_ip = request.client.host if request.client else "0.0.0.0"
        if ip_in_whitelist(client_ip):
            return await call_next(request)

        red = get_redis()
        if red is None:
            log.warning("rate_limit_redis_unavailable_skip")
            return await call_next(request)

        now = int(time.time())
        win_start = now - (now % self.window)
        key = f"rl:{client_ip}:{self.window}:{win_start}"

        try:
            v = await red.incr(key)
            if v == 1:
                await red.expire(key, self.window + 1)
        except Exception as e:
            log.warning("rate_limit_redis_op_failed", error=str(e))
            return await call_next(request)

        if v > self.limit:
            return JSONResponse({"detail": "Too Many Requests", "code": "RATE_LIMIT"}, status_code=HTTP_429_TOO_MANY_REQUESTS)

        return await call_next(request)
