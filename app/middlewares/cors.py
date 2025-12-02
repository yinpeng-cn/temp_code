from starlette.middleware.cors import CORSMiddleware
from app.config import settings

def build_cors():
    return CORSMiddleware(
        app=None,
        allow_origins=settings.cors_origins or ["*"] if settings.APP_ENV == "dev" else settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"]
    )
