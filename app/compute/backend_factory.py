from __future__ import annotations
from typing import Dict

import structlog

from app.inference.config_loader import DeviceConfig
from app.compute.backends.cpu_backend import CPUBackend
from app.compute.backends.torch_cpu_backend import TorchCPUBackend
from app.compute.backends.torch_cuda_backend import TorchCUDABackend
from app.compute.backends.opencl_backend import OpenCLBackend
from app.compute.backends.mindspore_backend import MindSporeBackend
from app.compute.backends.base import BaseMathBackend

log = structlog.get_logger()


class BackendFactory:
    def __init__(self) -> None:
        self._cache: Dict[str, BaseMathBackend] = {}

    def _key(self, backend_name: str, device_id: str) -> str:
        return f"{backend_name}:{device_id}"

    def get_or_create(self, backend_name: str, device: DeviceConfig) -> BaseMathBackend:
        key = self._key(backend_name, device.id)
        if key in self._cache:
            return self._cache[key]

        if backend_name == "cpu":
            backend = CPUBackend()
        elif backend_name == "torch_cpu":
            backend = TorchCPUBackend()
        elif backend_name == "torch_cuda":
            backend = TorchCUDABackend(index=device.index)
        elif backend_name == "opencl":
            backend = OpenCLBackend()
        elif backend_name == "mindspore":
            backend = MindSporeBackend()
        else:
            raise ValueError(f"Unknown backend {backend_name}")

        self._cache[key] = backend
        log.info("math_backend_created", backend=backend_name, device_id=device.id)
        return backend


backend_factory = BackendFactory()
