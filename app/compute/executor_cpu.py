# compute/executor_cpu.py
import asyncio

try:
    import torch
except Exception:
    torch = None


class CPUExecutor:
    """CPU 通用计算执行器（主要给旧接口使用，建议新代码统一走 MathBackend）"""

    def __init__(self) -> None:
        if torch is None:
            raise RuntimeError(
                "torch is not available, CPUExecutor cannot be used. "
                "Prefer using compute.backends.CPUBackend instead."
            )
        self.device = torch.device("cpu")

    async def run(self, func, payload):
        # func(payload, device) 风格的旧接口
        return await asyncio.to_thread(func, payload, self.device)
