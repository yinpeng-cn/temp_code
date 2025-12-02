from sqlalchemy.ext.asyncio import async_sessionmaker
from app.db.base import engine
from app.db.db_context import db_context

AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def get_db():
    async with AsyncSessionLocal() as session:
        token = db_context.set(session)  # 保存到上下文
        try:
            yield session
        finally:
            db_context.reset(token)  # 请求结束清理
