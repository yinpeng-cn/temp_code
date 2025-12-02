from __future__ import annotations

from typing import Any

import structlog

from app.inference.config_loader import DeviceConfig

log = structlog.get_logger()


class RKNNEngine:
    def __init__(self, device: DeviceConfig) -> None:
        self.device = device
        try:
            import rknn.api  # type: ignore  # noqa: F401
            self._rknn_available = True
        except Exception:
            self._rknn_available = False

    async def run(self, payload: Any) -> Any:
        if not self._rknn_available:
            raise RuntimeError("RKNN SDK not available for RKNNEngine")
        log.info("rknn_engine_run", device_id=self.device.id)
        return {"echo": payload, "device": self.device.id}
