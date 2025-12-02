from functools import wraps
from app.db.db_context import get_db_conn

def trans_auto_mgmt(func):
    """ 自动事务管理  类似 @Transactional """
    @wraps(func)
    async def wrapper(*args, **kwargs):

        session = get_db_conn()

        try:
            result = await func(*args, **kwargs)
            await session.commit()      # ⭐自动提交
            return result

        except Exception:
            await session.rollback()    # ❗异常自动回滚
            raise

    return wrapper
