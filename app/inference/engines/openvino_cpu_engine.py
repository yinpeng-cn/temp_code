from __future__ import annotations

from typing import Any

import structlog

from app.inference.config_loader import DeviceConfig

log = structlog.get_logger()


class OpenVINOEngine:
    def __init__(self, device: DeviceConfig) -> None:
        self.device = device
        try:
            import openvino  # type: ignore  # noqa: F401
            self._ov_available = True
        except Exception:
            self._ov_available = False

    async def run(self, payload: Any) -> Any:
        if not self._ov_available:
            log.warning("OpenVINO not available, using echo result", device_id=self.device.id)
            return {"echo": payload, "device": self.device.id}
        log.info("openvino_engine_run", device_id=self.device.id)
        return {"echo": payload, "device": self.device.id}
