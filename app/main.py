import json
import os
import importlib
import structlog
from typing import Any, Dict, List, Optional
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.status import HTTP_422_UNPROCESSABLE_ENTITY, HTTP_500_INTERNAL_SERVER_ERROR
from contextlib import asynccontextmanager
from app.config import settings
from app.logging_setup import setup_logging
from app.security_headers import SecurityHeadersMiddleware
from app.middlewares.request_id import RequestIDMiddleware
from app.middlewares.access_log import AccessLogMiddleware
from app.middlewares.rate_limit import RateLimitAndWhitelistMiddleware
from app.middlewares.https_redirect import maybe_https_middleware
from app.observability.metrics import setup_metrics
from app.observability.tracing import setup_tracing
from app.utils.responses import unified_error_response
# from app.superset_mount import try_mount_superset
# from app.single_ins import sample_ins

from app.inference.manager import inference_manager
from app.compute.compute_manager import compute_manager


from app.db.base import engine, Base

# -------------------- 日志初始化 --------------------
setup_logging()
log = structlog.get_logger()

# -------------------- 动态路由导入工具 --------------------
def _load_routers_config(path: str) -> Dict[str, Any]:
    """
    仅支持 JSON（避免额外依赖）。不存在时返回空配置。
    """
    if not os.path.exists(path):
        log.warning("routers_config_not_found", path=path)
        return {"routers": []}
    with open(path, "r", encoding="utf-8") as f:
        try:
            data = json.load(f) or {}
        except Exception as e:
            log.error("routers_config_parse_failed", path=path, error=str(e))
            return {"routers": []}
    if "routers" not in data or not isinstance(data["routers"], list):
        log.warning("routers_config_missing_list", path=path)
        return {"routers": []}
    return data

def _validate_item(item: Dict[str, Any]) -> bool:
    ok = True
    if "module" not in item:
        log.error("router_config_missing_key", key="module", item=item)
        ok = False
#    if not str(item.get("module", "")).startswith("app.routers."):
#        # 为安全起见，仅允许加载 app.routers.* 下的模块
#        log.error("router_module_not_allowed", module=item.get("module"))
#        ok = False
    return ok

def include_routers_from_config(app: FastAPI, path: Optional[str] = None) -> None:
    """
    根据 JSON 配置动态加载并注册路由。
    支持字段：
      - module: 必填，例如 "app.routers.user"
      - attr:   可选，默认 "router"
      - enabled: 可选，默认 true
      - prefix: 可选，覆盖 include_router(prefix=...)
      - tags:   可选，覆盖 include_router(tags=...)
      - include_in_schema: 可选，默认 true
    """
    cfg_path = path or getattr(settings, "ROUTERS_CONFIG", "routers.json")
    data = _load_routers_config(cfg_path)
    items: List[Dict[str, Any]] = data.get("routers", [])

    for i, item in enumerate(items):
        try:
            if not _validate_item(item):
                continue
            if not item.get("enabled", True):
                log.info("router_skipped_disabled", module=item.get("module"))
                continue

            module_name = item["module"]
            attr_name = item.get("attr", "router")
            mod = importlib.import_module(module_name)
            router = getattr(mod, attr_name, None)
            if router is None:
                log.error("router_attr_missing", module=module_name, attr=attr_name)
                continue

            kwargs = {
                # "prefix": item.get("prefix") or None,
                "tags": item.get("tags"),
                "include_in_schema": item.get("include_in_schema", True),
            }
            app.include_router(router, **{k: v for k, v in kwargs.items() if v is not None})
            log.info("router_included", module=module_name, **{k: v for k, v in kwargs.items() if v is not None})
        except Exception as e:
            log.exception("router_include_failed", index=i, item=item, error=str(e))

# -------------------- 生命周期：建表等 --------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        # async with engine.begin() as conn:
        async with  engine.connect() as conn:
            # await conn.run_sync(Base.metadata.create_all)
            # await conn.run_sync(Base.metadata.create_all)
            pass
        log.info("db_tables_ready")
        inference_manager.init_queues()
        await inference_manager.start_workers()
        yield
        await compute_manager.start_workers()

        ##注册全局全生命周期变量
        # app.state.store = store
    except Exception as e:
        log.exception("db_init_failed", error=str(e))
    yield
    # 可在此添加关闭资源逻辑
    try:
        await engine.dispose()
        log.info("db_engine_disposed")
    except Exception as e:
        log.exception("db_engine_dispose_failed", error=str(e))


# -------------------- 中间件 --------------------
middleware = [
    Middleware(RequestIDMiddleware),
#    Middleware(SecurityHeadersMiddleware),
    Middleware(AccessLogMiddleware),
#    Middleware(RateLimitAndWhitelistMiddleware),
    Middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins or ["*"] if settings.APP_ENV == "dev" else settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    ),
]

# 显式开启文档路径，避免被其它配置覆盖
app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    middleware=middleware,
    lifespan=lifespan,
)

# -------------------- 可观测性 --------------------
if settings.PROMETHEUS_ENABLED:
    setup_metrics(app)
#setup_tracing(app)

# -------------------- 动态注册路由（替代手工 include_router） --------------------
include_routers_from_config(app)

# -------------------- Superset 挂载 --------------------
#try_mount_superset(app)

# -------------------- 统一异常处理 --------------------
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return unified_error_response(HTTP_422_UNPROCESSABLE_ENTITY, "VALIDATION_ERROR", str(exc))

@app.middleware("http")
async def catch_all_exceptions(request: Request, call_next):
    try:
        response = await call_next(request)
        return response
    except Exception as e:
        log.exception("unhandled_exception", error=str(e))
        return unified_error_response(HTTP_500_INTERNAL_SERVER_ERROR, "INTERNAL_ERROR", "Internal Server Error")

# -------------------- 按需启用 HTTPS 跳转 --------------------
app = maybe_https_middleware(app)
