from __future__ import annotations

from typing import Any

import structlog

from app.inference.config_loader import DeviceConfig

log = structlog.get_logger()


class MindSporeAscendEngine:
    def __init__(self, device: DeviceConfig) -> None:
        self.device = device
        try:
            import mindspore  # noqa: F401
            self._ms_available = True
        except Exception:
            self._ms_available = False

    async def run(self, payload: Any) -> Any:
        if not self._ms_available:
            raise RuntimeError("MindSpore not available for MindSporeAscendEngine")
        log.info("mindspore_ascend_engine_run", device_id=self.device.id)
        return {"echo": payload, "device": self.device.id}
