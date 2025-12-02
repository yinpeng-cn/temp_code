"""
add_intf_std_def.py
-------------------
可直接复制为 `app/routers/items.py` 使用；或作为示例对照。
演示：数据库 CRUD、RBAC 控制、JWT 依赖注入的标准写法。

使用步骤：
1) 将本文件内容保存为 app/routers/items.py
2) 在 app/auth/rbac.py 中添加权限：
   admin: {"item:read", "item:write"}；user: {"item:read"}
3) 在 app/main.py 中注册：
   from app.routers import items
   app.include_router(items.router)
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

# 依赖：JWT + RBAC
from app.auth.dependencies import require_perm
# 依赖：数据库会话
from app.db.session import AsyncSessionLocal

# 如果你已创建模型 app/db/models/item.py，推荐直接导入：
# from app.db.models.item import Item

# 为了示例完整性，定义一个最小 ORM 模型（若你已有正式模型，请删除此段自行导入）
# 注意：正式项目中应将模型放到 app/db/models/item.py
from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, Numeric
Base = declarative_base()

class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True, index=True)
    price = Column(Numeric(10, 2), nullable=False)

# Pydantic 输入/输出模型
class ItemIn(BaseModel):
    name: str = Field(..., max_length=100)
    price: float = Field(..., ge=0)

class ItemOut(ItemIn):
    id: int
    class Config:
        from_attributes = True

# 依赖：获取数据库会话
async def get_session():
    async with AsyncSessionLocal() as session:
        yield session

# CRUD 函数（通常建议放到 app/db/crud_items.py，这里为示例简化写在同文件）
async def create_item(session: AsyncSession, name: str, price: float) -> Item:
    item = Item(name=name, price=price)
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item

async def list_items(session: AsyncSession, limit: int = 100) -> list[Item]:
    res = await session.execute(select(Item).limit(limit))
    return list(res.scalars())

async def get_item(session: AsyncSession, item_id: int) -> Item | None:
    res = await session.execute(select(Item).where(Item.id == item_id))
    return res.scalar_one_or_none()

async def delete_item(session: AsyncSession, item_id: int) -> bool:
    await session.execute(delete(Item).where(Item.id == item_id))
    await session.commit()
    return True

# 路由
router = APIRouter(prefix="/items", tags=["items"])

@router.get("", response_model=List[ItemOut], dependencies=[Depends(require_perm("item:read"))])
async def list_items_endpoint(session: AsyncSession = Depends(get_session)):
    return await list_items(session)

@router.post("", response_model=ItemOut, dependencies=[Depends(require_perm("item:write"))])
async def create_item_endpoint(data: ItemIn, session: AsyncSession = Depends(get_session)):
    # 简单重复名检查（真实项目建议加唯一索引约束/事务控制）
    existed = await session.execute(select(Item).where(Item.name == data.name))
    if existed.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Item name already exists")
    return await create_item(session, data.name, data.price)

@router.get("/{item_id}", response_model=ItemOut, dependencies=[Depends(require_perm("item:read"))])
async def get_item_endpoint(item_id: int, session: AsyncSession = Depends(get_session)):
    item = await get_item(session, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@router.delete("/{item_id}", dependencies=[Depends(require_perm("item:write"))])
async def delete_item_endpoint(item_id: int, session: AsyncSession = Depends(get_session)):
    # 不存在也当作成功处理（幂等删除）
    await delete_item(session, item_id)
    return {"deleted": True}

# 使用提示：
# - 初次运行时，模板会在应用启动阶段自动 create_all()。若你将 Item 放到 app/db/models/item.py，确保 Base.metadata 能被加载。
# - 在生产中，请使用 Alembic 做迁移，不要依赖 create_all()。
