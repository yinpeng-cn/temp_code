from __future__ import annotations

from typing import Any, Dict, Optional, List

import structlog

from app.compute.compute_manager import compute_manager
from app.inference.manager import inference_manager
from app.inference.runtime_config import load_platform_runtime_config

log = structlog.get_logger()


class UnifiedScheduler:
    """
    统一调度器：
    - 数学/通用计算 -> ComputeManager
    - 模型推理       -> InferenceManager

    同时读取 runtime_tasks.yaml，给未显式指定 priority 的任务提供默认优先级。
    """

    def __init__(self) -> None:
        self.runtime = load_platform_runtime_config()

    async def submit_math_task(
        self,
        task_name: str,
        payload: Any,
        *,
        priority: Optional[int] = None,
        cache_key: Optional[str] = None,
        timeout_sec: float = 10.0,
    ) -> Dict[str, Any]:
        rt = self.runtime.tasks.get(task_name)
        pri = priority if priority is not None else (rt.priority if rt else 10)
        log.info("unified_submit_math_task", task=task_name, priority=pri)
        return await compute_manager.submit_math(
            task_name=task_name,
            payload=payload,
            priority=pri,
            cache_key=cache_key,
            timeout_sec=timeout_sec,
        )

    async def submit_math_func(
        self,
        func,
        payload: Any,
        *,
        preferred_backends: Optional[List[str]] = None,
        required_capabilities: Optional[List[str]] = None,
        priority: int = 10,
        cache_key: Optional[str] = None,
        timeout_sec: float = 10.0,
    ) -> Dict[str, Any]:
        if preferred_backends is None:
            preferred_backends = ["cpu"]
        if required_capabilities is None:
            required_capabilities = ["cpu"]

        log.info(
            "unified_submit_math_func",
            preferred_backends=preferred_backends,
            required_capabilities=required_capabilities,
            priority=priority,
        )
        return await compute_manager.submit_func(
            func=func,
            payload=payload,
            preferred_backends=preferred_backends,
            required_capabilities=required_capabilities,
            priority=priority,
            cache_key=cache_key,
            timeout_sec=timeout_sec,
        )

    async def submit_inference(
        self,
        task_name: str,
        payload: Any,
        *,
        timeout_sec: float = 10.0,
    ) -> Dict[str, Any]:
        log.info("unified_submit_inference", task=task_name)
        return await inference_manager.submit(
            task_name=task_name,
            payload=payload,
            timeout_sec=timeout_sec,
        )


unified_scheduler = UnifiedScheduler()
