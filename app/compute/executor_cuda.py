# compute/executor_cuda.py
import asyncio

try:
    import torch
except Exception:
    torch = None


class CUDAExecutor:
    """使用 CUDA 设备执行通用计算（旧接口）"""

    def __init__(self, device_index: int = 0) -> None:
        if torch is None:
            raise RuntimeError(
                "torch is not available, CUDAExecutor cannot be used. "
                "Please install torch with CUDA support."
            )
        if not torch.cuda.is_available():
            raise RuntimeError("CUDA is not available")
        self.device = torch.device(f"cuda:{device_index}")

    async def run(self, func, payload):
        """在独立线程中执行计算函数，避免阻塞事件循环"""
        return await asyncio.to_thread(func, payload, self.device)
