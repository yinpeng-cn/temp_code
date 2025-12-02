from typing import Optional, List
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models.user import User
from app.auth.jwt import JWTService
from app.db.transaction import trans_auto_mgmt

@staticmethod
@trans_auto_mgmt
async def create_user(session: AsyncSession, username: str, email: str, password: str) -> User:
    # hashed = JWTService.hash_password(password)
    u = User(username=username, email=email, hashed_password=password)
    session.add(u)
    await session.commit()
    await session.refresh(u)
    return u

@staticmethod
async def get_user_by_id(session: AsyncSession, user_id: int) -> Optional[User]:
    res = await session.execute(select(User).where(User.id==user_id))
    return res.scalar_one_or_none()

@staticmethod
async def get_user_by_username(session: AsyncSession, username: str) -> Optional[User]:
    res = await session.execute(select(User).where(User.username==username))
    return res.scalar_one_or_none()

@staticmethod
async def list_users(session: AsyncSession, limit: int = 100) -> List[User]:
    res = await session.execute(select(User).limit(limit))
    return list(res.scalars())

@staticmethod
@trans_auto_mgmt
async def delete_user(session: AsyncSession, user_id: int) -> bool:
    await session.execute(delete(User).where(User.id==user_id))
    return True
