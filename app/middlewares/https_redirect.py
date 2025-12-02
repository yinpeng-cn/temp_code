from starlette.middleware.httpsredirect import HTTPSRedirectMiddleware as _HTTPS
from app.config import settings

def maybe_https_middleware(app):
    return _HTTPS(app) if settings.FORCE_HTTPS else app
