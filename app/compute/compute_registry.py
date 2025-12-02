from __future__ import annotations

from typing import Tuple, List
import structlog

from app.inference.config_loader import load_accelerator_config, DeviceConfig
from app.inference.runtime_config import load_platform_runtime_config
from app.compute.task_registry import task_registry, TaskSpec

log = structlog.get_logger()


class ComputeRegistry:
    def __init__(self) -> None:
        self.accel = load_accelerator_config()
        self.runtime = load_platform_runtime_config()

    def _iter_devices_for_current_platform(self):
        plat_name = self.runtime.name
        for dev in self.accel.devices:
            if dev.platform and dev.platform != plat_name:
                continue
            yield dev

    def select_for_task(self, task_name: str) -> Tuple[str, DeviceConfig, TaskSpec]:
        spec = task_registry.get(task_name)
        if not spec:
            raise ValueError(f"Task not registered: {task_name}")

        rt = self.runtime.tasks.get(task_name)
        if rt:
            preferred_backends = rt.preferred_backends or spec.preferred_backends
            required_caps = set(rt.required_capabilities or spec.required_capabilities)
        else:
            preferred_backends = spec.preferred_backends
            required_caps = set(spec.required_capabilities)

        for dev in self._iter_devices_for_current_platform():
            if required_caps and not required_caps.issubset(set(dev.capabilities)):
                continue

            for backend_name in preferred_backends:
                if backend_name == "torch_cuda" and dev.type != "gpu":
                    continue
                if backend_name == "cpu" and dev.type not in ("cpu", "gpu"):
                    continue

                log.info(
                    "compute_registry_select",
                    task=task_name,
                    backend=backend_name,
                    device_id=dev.id,
                )
                return backend_name, dev, spec

        raise RuntimeError(f"No suitable backend/device for task {task_name}")

    def select_for_task_name_free(
        self,
        preferred_backends: List[str],
        required_capabilities: List[str],
    ):
        required = set(required_capabilities)
        for dev in self._iter_devices_for_current_platform():
            if required and not required.issubset(set(dev.capabilities)):
                continue

            for backend_name in preferred_backends:
                if backend_name == "torch_cuda" and dev.type != "gpu":
                    continue
                if backend_name == "cpu" and dev.type not in ("cpu", "gpu"):
                    continue

                log.info(
                    "compute_registry_select_direct",
                    backend=backend_name,
                    device_id=dev.id,
                )
                return backend_name, dev, None

        raise RuntimeError("No suitable backend/device for direct func")


compute_registry = ComputeRegistry()
