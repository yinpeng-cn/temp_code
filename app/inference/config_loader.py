from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import yaml


CONFIG_ROOT = Path(__file__).resolve().parents[2] / "configs"


@dataclass
class DeviceConfig:
    id: str
    type: str
    capabilities: List[str]
    index: int
    role: str
    max_concurrency: int
    cpu_affinity: List[int] | None = None
    vendor: str | None = None
    platform: str | None = None


@dataclass
class AcceleratorConfig:
    devices: List[DeviceConfig]


@dataclass
class FrameworkConfig:
    name: str
    can_run_on_types: List[str]
    preferred_vendors: List[str]
    model_formats: List[str]


@dataclass
class TaskConfig:
    name: str
    preferred_frameworks: List[str]
    required_capabilities: List[str]


def _load_yaml(name: str) -> Dict[str, Any]:
    path = CONFIG_ROOT / name
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_accelerator_config() -> AcceleratorConfig:
    raw = _load_yaml("accelerator_config.yaml")
    devs_raw = raw.get("devices") or []
    devices: List[DeviceConfig] = []
    for d in devs_raw:
        devices.append(
            DeviceConfig(
                id=str(d["id"]),
                type=str(d["type"]),
                capabilities=list(map(str, d.get("capabilities", []))),
                index=int(d.get("index", 0)),
                role=str(d.get("role", "compute")),
                max_concurrency=int(d.get("max_concurrency", 1)),
                cpu_affinity=d.get("cpu_affinity"),
                vendor=d.get("vendor"),
                platform=d.get("platform"),
            )
        )
    return AcceleratorConfig(devices=devices)


def load_framework_config() -> Dict[str, FrameworkConfig]:
    raw = _load_yaml("framework_config.yaml")
    res: Dict[str, FrameworkConfig] = {}
    for f in raw.get("frameworks", []):
        cfg = FrameworkConfig(
            name=str(f["name"]),
            can_run_on_types=list(map(str, f.get("can_run_on_types", []))),
            preferred_vendors=list(map(str, f.get("preferred_vendors", []))),
            model_formats=list(map(str, f.get("model_formats", []))),
        )
        res[cfg.name] = cfg
    return res


def load_task_config() -> Dict[str, TaskConfig]:
    raw = _load_yaml("task_config.yaml")
    res: Dict[str, TaskConfig] = {}
    for t in raw.get("tasks", []):
        name = str(t["name"])
        cfg = TaskConfig(
            name=name,
            preferred_frameworks=list(map(str, t.get("preferred_frameworks", []))),
            required_capabilities=list(map(str, t.get("required_capabilities", []))),
        )
        res[name] = cfg
    return res
