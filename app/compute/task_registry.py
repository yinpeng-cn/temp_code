from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List

from app.compute.backends.base import BaseMathBackend


@dataclass
class TaskSpec:
    name: str
    func: Callable[[Any, BaseMathBackend], Any]
    preferred_backends: List[str]
    required_capabilities: List[str]


class TaskRegistry:
    def __init__(self) -> None:
        self._tasks: Dict[str, TaskSpec] = {}

    def register(
        self,
        name: str,
        func: Callable[[Any, BaseMathBackend], Any],
        preferred_backends: List[str],
        required_capabilities: List[str],
    ) -> None:
        self._tasks[name] = TaskSpec(
            name=name,
            func=func,
            preferred_backends=preferred_backends,
            required_capabilities=required_capabilities,
        )

    def get(self, name: str) -> TaskSpec:
        return self._tasks[name]


task_registry = TaskRegistry()
