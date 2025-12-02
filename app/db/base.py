from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.ext.asyncio import create_async_engine
from app.config import settings

class Base(DeclarativeBase):
    pass

if settings.LOG_LEVEL.upper() == "DEBUG":
    engine = create_async_engine(settings.DB_URL, echo=True, future=True)
else:
    engine = create_async_engine(settings.DB_URL, echo=False, future=True)