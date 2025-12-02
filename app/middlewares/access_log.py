import time
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
import structlog
from user_agents import parse as ua_parse
from app.logging_setup import redact_headers

log = structlog.get_logger()

class AccessLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        client_ip = request.client.host if request.client else "-"
        ua = ua_parse(request.headers.get("user-agent", ""))
        try:
            response: Response = await call_next(request)
            status = response.status_code
        except Exception as e:
            status = 500
            raise e
        finally:
            duration_ms = int((time.perf_counter() - start) * 1000)
            log.info(
                "access",
                method=request.method,
                path=request.url.path,
                query=str(request.url.query)[:512],
                status=status,
                duration_ms=duration_ms,
                client_ip=client_ip,
                ua_browser=ua.browser.family,
                ua_os=ua.os.family,
                headers=redact_headers(dict(request.headers)),
                request_id=getattr(request.state, "request_id", "-"),
            )
        return response
