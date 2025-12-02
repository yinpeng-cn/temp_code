from starlette.middleware.wsgi import WSGIMiddleware
from app.config import settings

# def try_mount_superset(app):
#     if not settings.SUPERSET_ENABLED:
#         return
#     try:
#         from superset.app import create_app
#         flask_app = create_app()
#         app.mount(settings.SUPERSET_MOUNT_PREFIX, WSGIMiddleware(flask_app))
#     except Exception as e:
#         import structlog
#         structlog.get_logger().warning("superset_mount_failed", error=str(e))
