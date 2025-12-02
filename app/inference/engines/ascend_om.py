"""Ascend 推理引擎（基于 MindSpore Lite Python 接口）"""

from typing import Any, Dict, Optional
import time

import numpy as np
import mindspore_lite as mslite  # type: ignore

from .base import BaseInferEngine


class AscendLiteInferEngine(BaseInferEngine):
    """使用 MindSpore Lite 在 Ascend 上做推理"""

    def __init__(self, device_id: str, device_index: int = 0) -> None:
        super().__init__(device_id)
        self.device_index = device_index
        self._context: Optional[mslite.Context] = None
        self._model: Optional[mslite.Model] = None
        self._init_context()

    def _init_context(self) -> None:
        ctx = mslite.Context()
        ctx.target = ["ascend"]
        ctx.ascend.device_id = self.device_index
        self._context = ctx

    def load_model(self, model_path: str) -> None:
        if self._context is None:
            self._init_context()
        model = mslite.Model()
        model.build_from_file(model_path, mslite.ModelType.MINDIR, self._context)
        self._model = model

    async def infer(self, data: Any) -> Dict[str, Any]:
        if self._model is None:
            raise RuntimeError("Ascend model is not loaded")

        inputs = self._model.get_inputs()
        if not inputs:
            raise RuntimeError("Ascend model has no inputs")

        arr = np.asarray(data, dtype=np.float32)
        shape = inputs[0].shape
        try:
            arr = arr.reshape(shape)
        except Exception:
            pass

        inputs[0].set_data_from_numpy(arr)

        t0 = time.perf_counter()
        outputs = self._model.predict(inputs)
        latency_ms = (time.perf_counter() - t0) * 1000

        if not outputs:
            raise RuntimeError("Ascend model produced no outputs")

        out_arr = outputs[0].get_data_to_numpy()
        return {
            "device_id": self.device_id,
            "latency_ms": latency_ms,
            "output": out_arr.tolist(),
            "backend": "mindspore_lite_ascend",
        }
