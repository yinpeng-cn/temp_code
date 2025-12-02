import logging, sys, re, json
import structlog
from typing import Any, Mapping
from app.config import settings

from structlog.processors import CallsiteParameterAdder
from structlog.processors import CallsiteParameter



SENSITIVE_KEYS = {"password", "passwd", "secret", "token", "authorization", "cookie", "set-cookie"}
_redact_val = "[REDACTED]"
header_sensitive = {"authorization", "cookie", "set-cookie"}

def _redact(obj: Any):
    try:
        from collections.abc import Mapping as _Mapping
        if isinstance(obj, _Mapping):
            return {k: (_redact_val if k.lower() in SENSITIVE_KEYS else _redact(v)) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return type(obj)(_redact(x) for x in obj)
        if isinstance(obj, str):
            if re.search(r"(eyJ|Bearer\s+)[A-Za-z0-9\-_.]+", obj):
                return _redact_val
        return obj
    except Exception:
        return obj

class RedactingJSONRenderer:
    def __call__(self, logger, name, event_dict):
        event_dict = _redact(event_dict)
        return json.dumps(event_dict, ensure_ascii=False, separators=(",", ":"))

def setup_logging():
    timestamper = structlog.processors.TimeStamper(fmt="iso")
    if settings.APP_ENV.upper() == "DEV" :
        structlog.configure(
            processors=[
                structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S"),
                CallsiteParameterAdder(
                  {
                        CallsiteParameter.FILENAME,
                        CallsiteParameter.MODULE,
                        CallsiteParameter.FUNC_NAME,
                        CallsiteParameter.LINENO,
                        CallsiteParameter.PROCESS,
                  }
                ),
                structlog.contextvars.merge_contextvars,
                timestamper,
                structlog.processors.add_log_level,
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                RedactingJSONRenderer() if settings.LOG_JSON else structlog.dev.ConsoleRenderer(),
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
    else :
        structlog.configure(
            processors=[
                structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S"),
                structlog.contextvars.merge_contextvars,
                timestamper,
                structlog.processors.add_log_level,
                structlog.processors.StackInfoRenderer(),
                structlog.processors.format_exc_info,
                RedactingJSONRenderer() if settings.LOG_JSON else structlog.dev.ConsoleRenderer(),
            ],
            logger_factory=structlog.stdlib.LoggerFactory(),
            wrapper_class=structlog.stdlib.BoundLogger,
            cache_logger_on_first_use=True,
        )
    level = getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    logging.basicConfig(level=level, stream=sys.stdout)

def redact_headers(headers: Mapping[str, str]):
    return {k: (_redact_val if k.lower() in header_sensitive else v) for k, v in headers.items()}
