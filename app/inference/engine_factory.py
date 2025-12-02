from __future__ import annotations

from typing import Dict

import structlog

from app.inference.config_loader import DeviceConfig
from app.inference.engines.pytorch_engine import PytorchEngine
from app.inference.engines.rknn_engine import RKNNEngine
from app.inference.engines.mindspore_ascend_engine import MindSporeAscendEngine
from app.inference.engines.openvino_cpu_engine import OpenVINOEngine

log = structlog.get_logger()


class EngineFactory:
    def __init__(self) -> None:
        self._cache: Dict[str, object] = {}

    def _key(self, framework: str, device_id: str) -> str:
        return f"{framework}:{device_id}"

    def get_or_create(self, framework: str, device: DeviceConfig):
        key = self._key(framework, device.id)
        if key in self._cache:
            return self._cache[key]

        if framework == "pytorch":
            engine = PytorchEngine(device)
        elif framework == "rknn":
            engine = RKNNEngine(device)
        elif framework == "mindspore_ascend":
            engine = MindSporeAscendEngine(device)
        elif framework == "openvino_cpu":
            engine = OpenVINOEngine(device)
        elif framework == "cpu_fallback":
            engine = OpenVINOEngine(device)
        else:
            raise ValueError(f"Unknown framework: {framework}")

        self._cache[key] = engine
        log.info("inference_engine_created", framework=framework, device_id=device.id)
        return engine


engine_factory = EngineFactory()
