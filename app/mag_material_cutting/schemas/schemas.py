from pydantic import BaseModel
from typing import List, Optional

# 切割优化请求参数模型
class OrderRequest(BaseModel):
    product_length: float
    product_width: float
    product_height: float
    finished_goods_threshold: float
    green_blank_threshold: float
    top_n: Optional[int] = 5  # 新增：返回方案数量，默认5个
    customer_id: str = None
    production_id: str = None
    order_quantity: int = None


# 单个切割方案
class CuttingSolution(BaseModel):
    optimal_material_code: str
    optimal_erp_code: str
    utilization_rate: float
    total_loss: float
    cutting_scheme: str
    material_type: str  # 新增：物料类型标识

# 多个切割方案响应
class CuttingSolutions(BaseModel):
    solutions: List[CuttingSolution]
    total_count: int
    best_solution_index: int = 0

# 文件导入请求（新增SHA256校验）
class ImportRequest(BaseModel):
    file_sha256: Optional[str] = None  # 文件SHA256校验值

class ImportResponse(BaseModel):
    success: bool
    message: str
    imported_count: int = 0
    error_count: int = 0
    file_sha256: Optional[str] = None  # 服务端计算的文件SHA256