"""RKNN Toolkit Lite2 推理引擎"""

from typing import Any, Dict, Optional, List
import time

import numpy as np
from rknnlite.api import RKNNLite  # type: ignore

from .base import BaseInferEngine


class RKNNLiteInferEngine(BaseInferEngine):
    """RKNN NPU 推理引擎（适用于 RK3576 / RK3588 等）"""

    def __init__(self, device_id: str) -> None:
        super().__init__(device_id)
        self._rknn: Optional[RKNNLite] = None
        self._inited: bool = False

    def load_model(self, model_path: str) -> None:
        rknn = RKNNLite()
        ret = rknn.load_rknn(model_path)
        if ret != 0:
            raise RuntimeError(f"load_rknn failed, ret={ret}")
        ret = rknn.init_runtime()
        if ret != 0:
            raise RuntimeError(f"init_runtime failed, ret={ret}")
        self._rknn = rknn
        self._inited = True

    async def infer(self, data: Any) -> Dict[str, Any]:
        if not self._inited or self._rknn is None:
            raise RuntimeError("RKNN model is not loaded")

        arr = np.asarray(data, dtype=np.float32)
        if arr.ndim == 1:
            arr = np.expand_dims(arr, 0)

        t0 = time.perf_counter()
        outputs: List[np.ndarray] = self._rknn.inference(inputs=[arr])  # type: ignore
        latency_ms = (time.perf_counter() - t0) * 1000

        if not outputs:
            raise RuntimeError("RKNN inference returned no outputs")
        out = outputs[0]

        return {
            "device_id": self.device_id,
            "latency_ms": latency_ms,
            "output": out.tolist(),
            "backend": "rknn_lite",
        }
