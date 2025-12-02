from sqlalchemy import Column, String, Float, Integer
from app.db.base import Base

# 物料库存表模型
class MaterialInventory(Base):
    __tablename__ = "t_mat_inventory"  # 数据库表名
    c_material_code = Column(String, primary_key=True)  # 物料编码（主键）
    c_erp_code = Column(String)  # ERP编码（用于区分成品/光坯）
    n_length = Column(Float)  # 物料长度
    n_width = Column(Float)   # 物料宽度
    n_height = Column(Float)  # 物料高度
    n_quantity = Column(Integer)  # 库存数量