from contextvars import ContextVar
from sqlalchemy.ext.asyncio import AsyncSession

# 当前请求正在使用的数据库session
db_context: ContextVar[AsyncSession | None] = ContextVar("db_context", default=None)

def get_db_conn() -> AsyncSession:
    db = db_context.get()
    if not db:
        raise RuntimeError("当前没有数据库会话，必须在 Depends(get_db) 下才能调用！")
    return db
