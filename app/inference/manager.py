from __future__ import annotations

from typing import Any, Dict, List

import asyncio
import structlog

from app.inference.config_loader import (
    load_accelerator_config,
    load_framework_config,
    load_task_config,
)
from app.inference.runtime_config import load_platform_runtime_config
from app.inference.engine_factory import engine_factory

log = structlog.get_logger()


class InferenceManager:
    def __init__(self) -> None:
        self.accel = load_accelerator_config()
        self.frameworks = load_framework_config()
        self.task_cfg = load_task_config()
        self.runtime = load_platform_runtime_config()

    def _select_frameworks_for_task(self, task_name: str) -> List[str]:
        rt = self.runtime.tasks.get(task_name)
        if rt and rt.preferred_frameworks:
            return rt.preferred_frameworks

        t = self.task_cfg.get(task_name)
        if t:
            return t.preferred_frameworks

        return ["cpu_fallback"]

    def _select_devices_for_framework(self, framework: str, task_name: str):
        fw = self.frameworks.get(framework)
        if not fw:
            return []

        rt = self.runtime.tasks.get(task_name)
        required_caps = set(rt.required_capabilities if rt else [])

        plat_name = self.runtime.name

        candidates = []
        for dev in self.accel.devices:
            if dev.platform and dev.platform != plat_name:
                continue

            if fw.can_run_on_types and dev.type not in fw.can_run_on_types:
                continue

            if required_caps and not required_caps.issubset(set(dev.capabilities)):
                continue

            candidates.append(dev)
        return candidates

    async def submit(self, task_name: str, payload: Any, timeout_sec: float = 10.0) -> Dict[str, Any]:
        frameworks = self._select_frameworks_for_task(task_name)
        last_error: Exception | None = None

        for fw_name in frameworks:
            devices = self._select_devices_for_framework(fw_name, task_name)
            if not devices:
                log.info("inference_no_device_for_framework", framework=fw_name, task=task_name)
                continue

            for dev in devices:
                try:
                    engine = engine_factory.get_or_create(fw_name, dev)
                    log.info("inference_run_start", task=task_name, framework=fw_name, device_id=dev.id)
                    coro = engine.run(payload)
                    result = await asyncio.wait_for(coro, timeout=timeout_sec)
                    return {
                        "output": result,
                        "framework": fw_name,
                        "device_id": dev.id,
                    }
                except Exception as e:  # noqa: BLE001
                    log.warning(
                        "inference_run_failed",
                        task=task_name,
                        framework=fw_name,
                        device_id=dev.id,
                        error=str(e),
                    )
                    last_error = e
                    continue

        if last_error is not None:
            raise last_error
        raise RuntimeError(f"No available framework/device for task {task_name}")


inference_manager = InferenceManager()
