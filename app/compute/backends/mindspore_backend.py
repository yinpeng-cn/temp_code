from __future__ import annotations

from typing import Any
import numpy as np

from .base import BaseMathBackend

try:
    import mindspore as ms
    from mindspore import ops
except ImportError:
    ms = None
    ops = None


class MindSporeBackend(BaseMathBackend):
    """基于 MindSpore 的数学后端（主要用于 Ascend / 昇腾场景）"""

    name = "mindspore"

    def __init__(self) -> None:
        # 显式检查，避免后面调用时才炸
        if ms is None or ops is None:
            raise RuntimeError(
                "MindSpore is not available. "
                "Please install mindspore and ensure it is importable "
                "before using MindSporeBackend."
            )

    # ------------------ 基本张量 & 转换 ------------------

    def tensor(self, data: Any):
        return ms.Tensor(data, ms.float32)

    def as_numpy(self, data: Any) -> np.ndarray:
        if isinstance(data, ms.Tensor):
            return data.asnumpy()
        return np.asarray(data, dtype=np.float32)

    def to_scalar(self, x: Any) -> float:
        if isinstance(x, ms.Tensor):
            return float(x.asnumpy().item())
        return float(x)

    # ------------------ 标量运算 ------------------

    def add(self, a, b):
        return ops.add(a, b)

    def sub(self, a, b):
        return ops.sub(a, b)

    def mul(self, a, b):
        return ops.mul(a, b)

    def div(self, a, b):
        return ops.div(a, b)

    def floor(self, x):
        return ops.floor(x)

    def ceil(self, x):
        return ops.ceil(x)

    def sqrt(self, x):
        return ops.sqrt(x)

    def min(self, a, b):
        return ops.minimum(a, b)

    def max(self, a, b):
        return ops.maximum(a, b)

    # ------------------ 归约 & 线性代数 ------------------

    def sum(self, x):
        return ops.reduce_sum(x)

    def mean(self, x):
        return ops.reduce_mean(x)

    def dot(self, a, b):
        # 按照 1 维轴做张量点积
        return ops.tensor_dot(a, b, axes=1)

    def matmul(self, a, b):
        return ops.matmul(a, b)
