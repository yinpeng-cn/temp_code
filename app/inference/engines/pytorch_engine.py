from __future__ import annotations

from typing import Any

import structlog

from app.inference.config_loader import DeviceConfig

log = structlog.get_logger()


class PytorchEngine:
    def __init__(self, device: DeviceConfig) -> None:
        self.device = device
        try:
            import torch  # noqa: F401
            self._torch_available = True
        except Exception:
            self._torch_available = False

    async def run(self, payload: Any) -> Any:
        if not self._torch_available:
            raise RuntimeError("torch is not available for PytorchEngine")
        log.info("pytorch_engine_run", device_id=self.device.id)
        return {"echo": payload, "device": self.device.id}
