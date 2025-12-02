from sqlalchemy import select, and_, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.mag_material_cutting.db.models import MaterialInventory
from app.db.transaction import trans_auto_mgmt


# class MaterialInventoryRepository:
#     """物料库存数据库操作仓库类"""
#
#     def __init__(self, db_session: AsyncSession):
#         self.db_session = db_session

@staticmethod
async def get_finished_goods_with_stock(db_session :AsyncSession) -> list[MaterialInventory]:
    """查询有库存的成品（ERP以CP-开头）"""
    result = await db_session.execute(
        select(MaterialInventory).
        where(
            and_(
                MaterialInventory.c_erp_code.like("CP-%"),
                MaterialInventory.n_quantity > 0
            )
        )
    )
    return result.scalars().all()

@staticmethod
async def get_green_blank_with_stock(db_session: AsyncSession) -> list[MaterialInventory]:
    """查询有库存的光坯（ERP以GP-开头）"""
    result = await db_session.execute(
         select(MaterialInventory).where(
            and_(  # 显式使用and_组合条件
                MaterialInventory.c_erp_code.like("GP-%"),
                MaterialInventory.n_quantity > 0
                )
            )
        )
    return result.scalars().all()

@staticmethod
async def get_green_blank_no_stock(db_session: AsyncSession) -> list[MaterialInventory]:
    """查询无库存的光坯（ERP以GP-开头）"""
    result = await db_session.execute(
        select(MaterialInventory).where(
            and_(  # 显式使用and_组合条件
                MaterialInventory.c_erp_code.like("GP-%"),
                MaterialInventory.n_quantity == 0
                )
            )
        )
    return result.scalars().all()

@staticmethod
@trans_auto_mgmt  # 自动管理事务（提交/回滚）
async def clear_all(db_session: AsyncSession) -> None:
        """清空所有物料库存数据"""
        # 仅执行删除操作，无需手动调用commit（由装饰器处理）
        await db_session.execute(delete(MaterialInventory))  # 补充了缺失的右括号

@staticmethod
@trans_auto_mgmt
async def add_batch(db_session: AsyncSession, items: list[MaterialInventory]) -> None:
    """批量添加物料库存数据"""
    db_session.add_all(items)