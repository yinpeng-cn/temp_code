from __future__ import annotations
from typing import Any, Dict

from app.compute.backends.base import BaseMathBackend
from app.compute.task_registry import task_registry


def cutting_compute(payload: Dict[str, Any], backend: BaseMathBackend) -> Dict[str, float]:
    """
    示例 cutting 任务，演示如何使用抽象数学后端。
    真实项目中，你可以把 cutting.py 的几何/优化逻辑迁移进来。
    """
    mat_l = payload["material_length"]
    mat_w = payload["material_width"]
    prod_l = payload["product_length"]
    prod_w = payload["product_width"]

    mL = backend.tensor(mat_l)
    mW = backend.tensor(mat_w)
    pL = backend.tensor(prod_l)
    pW = backend.tensor(prod_w)

    nL = backend.floor(mL / pL)
    nW = backend.floor(mW / pW)
    total = backend.mul(nL, nW)

    return {
        "nL": backend.to_scalar(nL),
        "nW": backend.to_scalar(nW),
        "total": backend.to_scalar(total),
    }


# 将 cutting 注册到 TaskRegistry
task_registry.register(
    name="cutting",
    func=cutting_compute,
    preferred_backends=["cpu", "torch_cpu", "torch_cuda"],
    required_capabilities=["cpu"],
)
