from typing import Any, Dict, Optional
import time

import torch

from .base import BaseInferEngine


class CPUFallbackInferEngine(BaseInferEngine):
    """CPU 回退推理引擎，用于无 GPU/NPU 时"""

    def __init__(self, device_id: str = "cpu") -> None:
        super().__init__(device_id)
        self.device = torch.device("cpu")
        self.model: Optional[torch.nn.Module] = None

    def load_model(self, model_path: str) -> None:
        self.model = torch.jit.load(model_path, map_location=self.device)
        self.model.eval()

    async def infer(self, data: Any) -> Dict[str, Any]:
        if self.model is None:
            raise RuntimeError("Model is not loaded")

        t0 = time.perf_counter()
        with torch.no_grad():
            x = torch.as_tensor(data, device=self.device)
            out = self.model(x)
        latency_ms = (time.perf_counter() - t0) * 1000

        return {
            "device_id": self.device_id,
            "latency_ms": latency_ms,
            "output": out.detach().cpu().numpy().tolist(),
            "backend": "cpu_fallback",
        }
