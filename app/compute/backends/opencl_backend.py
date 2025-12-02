from __future__ import annotations

from typing import Any, Optional
import numpy as np

from .base import BaseMathBackend

try:
    import pyopencl as cl
except ImportError:
    cl = None


class OpenCLBackend(BaseMathBackend):
    """
    OpenCL 数学后端骨架：
    - 适配 x86 + NVIDIA (OpenCL 驱动) 或 RK + Mali GPU
    - 当前实现为“混合模型”：数据仍以 NumPy 存在，
      预留接口将来的大算子可 offload 到 OpenCL kernel。
    """

    def __init__(
        self,
        platform_index: int = 0,
        device_index: int = 0,
        queue_properties: Optional[int] = None,
    ) -> None:
        if cl is None:
            raise RuntimeError("pyopencl is not installed")

        platforms = cl.get_platforms()
        if platform_index >= len(platforms):
            raise RuntimeError(f"OpenCL platform index {platform_index} out of range")

        platform = platforms[platform_index]
        devices = platform.get_devices()
        if device_index >= len(devices):
            raise RuntimeError(f"OpenCL device index {device_index} out of range")

        self.device = devices[device_index]
        self.context = cl.Context(devices=[self.device])
        self.queue = cl.CommandQueue(self.context, properties=queue_properties or 0)

        self._program = None  # 预留自定义 kernel program

    def tensor(self, data: Any):
        return np.asarray(data, dtype=np.float32)

    def as_numpy(self, data: Any) -> np.ndarray:
        return np.asarray(data, dtype=np.float32)

    def to_scalar(self, x: Any) -> float:
        arr = np.asarray(x, dtype=np.float32)
        return float(arr.reshape(-1)[0])

    def add(self, a, b): return np.asarray(a) + np.asarray(b)
    def sub(self, a, b): return np.asarray(a) - np.asarray(b)
    def mul(self, a, b): return np.asarray(a) * np.asarray(b)
    def div(self, a, b): return np.asarray(a) / np.asarray(b)

    def floor(self, x): return np.floor(x)
    def ceil(self, x): return np.ceil(x)
    def sqrt(self, x): return np.sqrt(x)
    def min(self, a, b): return np.minimum(a, b)
    def max(self, a, b): return np.maximum(a, b)

    def sum(self, x): return np.sum(x)
    def mean(self, x): return np.mean(x)

    def dot(self, a, b): return np.dot(a, b)
    def matmul(self, a, b): return np.matmul(a, b)

    def _build_program(self, src: str) -> None:
        self._program = cl.Program(self.context, src).build()
