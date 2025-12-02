from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import computed_field
from typing import List

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_ENV: str = "dev"
    APP_NAME: str = "mag_cut"
    HOST: str = "0.0.0.0"
    PORT: int = 12345

    LOG_LEVEL :str = "DEBUG"
    LOG_JSON: bool = True
    FORCE_HTTPS: bool = False

    CORS_ALLOW_ORIGINS: str = ""

    # DB
    DB_URL: str = "sqlite+aiosqlite:///./mag_material_opt.db"

    # Security headers
    CSP_DEFAULT_SRC: str = "'self'"

    # Rate limit
    RATE_LIMIT_ENABLED: bool = False
    RATE_LIMIT_REDIS_URL: str = "redis://localhost:6379/0"
    RATE_LIMIT_DEFAULT: str = "100/minute"
    ALLOWED_IP_WHITELIST: str = ""

    # Auth
    JWT_SECRET: str = "please-change-me"
    JWT_ALG: str = "HS256"
    JWT_EXPIRE_MIN: int = 60
    RBAC_DEFAULT_ROLE: str = "user"

    # Observability
    OTLP_ENDPOINT: str = "http://localhost:4318"
    OTEL_SERVICE_NAME: str = "fastapi-bestpractices"
    PROMETHEUS_ENABLED: bool = False

    # Superset
    # SUPERSET_ENABLED: bool = False
    # SUPERSET_MOUNT_PREFIX: str = "/superset"
    # SUPERSET_LOAD_EXAMPLES: bool = False
    # SUPERSET_ADMIN_USERNAME: str = "admin"
    # SUPERSET_ADMIN_PASSWORD: str = "admin"
    # SUPERSET_ADMIN_EMAIL: str = "admin@example.com"
    # SUPERSET_ADMIN_FIRSTNAME: str = "Superset"
    # SUPERSET_ADMIN_LASTNAME: str = "Admin"

    #dynamic load router
    ROUTERS_CONFIG: str = "routers.json"
    #ACO算法参数
    ANTC_ANT_COUNT :int = 15
    ANTC_ITER_COUNT :int = 30
    ANTC_DECAY :float = 0.9
    ANTC_ALPHA :float = 1.0
    ANTC_BETA :float = 5.0
    @computed_field
    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.CORS_ALLOW_ORIGINS.split(",") if o.strip()]

    @computed_field
    @property
    def whitelist(self) -> List[str]:
        return [ip.strip() for ip in self.ALLOWED_IP_WHITELIST.split(",") if ip.strip()]

settings = Settings()
