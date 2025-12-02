from pydantic import BaseModel
from typing import Optional


class CuttingConfig(BaseModel):
    """切割算法配置参数"""

    # 切割损耗参数
    CUT_LOSS: float = 0.01

    # 返回方案数量
    DEFAULT_SOLUTION_COUNT: int = 5
    MAX_SOLUTION_COUNT: int = 20

    # 算法参数
    FINISHED_GOODS_PRIORITY: int = 1  # 成品优先级
    GREEN_BLANK_PRIORITY: int = 2  # 光坯优先级

    # 文件校验配置
    ALLOWED_FILE_TYPES: list = [".csv", ".txt"]
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB


# 全局配置实例
cutting_config = CuttingConfig()