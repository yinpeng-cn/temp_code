from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import os
import yaml


CONFIG_PATH = Path(__file__).resolve().parents[2] / "configs" / "runtime_tasks.yaml"


@dataclass
class ComputeBackendConfig:
    auto_select: bool = True
    default_type: str = "numba"
    use_cuda: bool = True


@dataclass
class TaskRuntimeConfig:
    name: str
    kind: str  # "compute" or "inference"
    preferred_backends: List[str]
    required_capabilities: List[str]
    preferred_frameworks: List[str]
    priority: int = 10


@dataclass
class PlatformRuntimeConfig:
    name: str
    compute_backend: ComputeBackendConfig
    tasks: Dict[str, TaskRuntimeConfig]


def _load_yaml(path: Path) -> Dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"runtime_tasks config not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _select_platform(raw_cfg: Dict[str, Any]) -> str:
    env_val = os.getenv("AI_PLATFORM")
    if env_val:
        return env_val
    current = raw_cfg.get("current_platform")
    if current:
        return current
    return "x86_nvidia"


def load_platform_runtime_config() -> PlatformRuntimeConfig:
    raw = _load_yaml(CONFIG_PATH)
    plat_name = _select_platform(raw)

    platforms = raw.get("platforms") or {}
    plat_cfg = platforms.get(plat_name)
    if not plat_cfg:
        raise ValueError(f"platform '{plat_name}' not found in runtime_tasks.yaml")

    cb_raw = plat_cfg.get("compute_backend") or {}
    cb_cfg = ComputeBackendConfig(
        auto_select=bool(cb_raw.get("auto_select", True)),
        default_type=str(cb_raw.get("default_type", "numba")),
        use_cuda=bool(cb_raw.get("use_cuda", True)),
    )

    tasks_raw = plat_cfg.get("tasks") or {}
    tasks: Dict[str, TaskRuntimeConfig] = {}

    for name, t in tasks_raw.items():
        kind = str(t.get("kind", "compute"))
        preferred_backends = t.get("preferred_backends") or []
        required_caps = t.get("required_capabilities") or []
        preferred_frameworks = t.get("preferred_frameworks") or []
        priority = int(t.get("priority", 10))

        tasks[name] = TaskRuntimeConfig(
            name=name,
            kind=kind,
            preferred_backends=list(map(str, preferred_backends)),
            required_capabilities=list(map(str, required_caps)),
            preferred_frameworks=list(map(str, preferred_frameworks)),
            priority=priority,
        )

    return PlatformRuntimeConfig(
        name=plat_name,
        compute_backend=cb_cfg,
        tasks=tasks,
    )
