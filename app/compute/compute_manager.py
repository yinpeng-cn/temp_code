from __future__ import annotations

import asyncio
import os
import time
from dataclasses import dataclass
from typing import Any, Optional, Literal, Callable, List, Dict

import psutil
import structlog

from app.compute.compute_registry import compute_registry
from app.compute.backend_factory import backend_factory
from app.compute.plugins.queue_priority import PriorityQueuePlugin
from app.compute.plugins.cache_lru import LRUCachePlugin
from app.compute.plugins.metrics_basic import MetricsPlugin

log = structlog.get_logger()

JobKind = Literal["registered_task", "direct_func"]


@dataclass
class ComputeJob:
    kind: JobKind
    task_name: Optional[str]
    func: Optional[Callable]
    payload: Any
    preferred_backends: Optional[List[str]]
    required_capabilities: Optional[List[str]]
    priority: int
    cache_key: Optional[str]
    timeout_sec: float
    future: asyncio.Future



class ComputeManager:
    """统一数学计算调度器

    支持两类任务：
    - registered_task: 通过 TaskRegistry 注册的大型任务（如 cutting）
    - direct_func: 直接传入函数的小型任务（无需注册）
    """

    def __init__(
        self,
        *,
        enable_priority: bool = True,
        enable_cache: bool = True,
        enable_metrics: bool = True,
        max_concurrency: int = 4,
        cpu_affinity: Optional[List[int]] = None,
    ) -> None:
        self.enable_priority = enable_priority
        self.enable_cache = enable_cache
        self.enable_metrics = enable_metrics

        self._priority_queue = PriorityQueuePlugin() if enable_priority else None
        self._fallback_queue: "asyncio.Queue[ComputeJob]" = asyncio.Queue()

        self._cache = LRUCachePlugin(max_size=512) if enable_cache else None
        self._metrics = MetricsPlugin() if enable_metrics else None

        self._max_concurrency = max_concurrency
        self._cpu_affinity = cpu_affinity
        self._workers_started = False

    async def _put_job(self, job: ComputeJob) -> None:
        if self.enable_priority and self._priority_queue is not None:
            await self._priority_queue.put(job, job.priority)
        else:
            await self._fallback_queue.put(job)

    async def _get_job(self) -> ComputeJob:
        if self.enable_priority and self._priority_queue is not None:
            return await self._priority_queue.get()
        return await self._fallback_queue.get()

    def _task_done(self) -> None:
        if self.enable_priority and self._priority_queue is not None:
            self._priority_queue.task_done()
        else:
            self._fallback_queue.task_done()

    async def start_workers(self) -> None:
        if self._workers_started:
            return
        self._workers_started = True

        for idx in range(self._max_concurrency):
            asyncio.create_task(self._worker_loop(idx))

        log.info("compute_workers_started", workers=self._max_concurrency)

    async def submit_math(
        self,
        task_name: str,
        payload: Any,
        *,
        priority: int = 10,
        cache_key: Optional[str] = None,
        timeout_sec: float = 10.0,
    ) -> Dict[str, Any]:
        loop = asyncio.get_running_loop()
        fut: asyncio.Future = loop.create_future()

        job = ComputeJob(
            kind="registered_task",
            task_name=task_name,
            func=None,
            payload=payload,
            preferred_backends=None,
            required_capabilities=None,
            priority=priority,
            cache_key=cache_key,
            timeout_sec=timeout_sec,
            future=fut,
        )

        if self._metrics:
            self._metrics.on_submit()

        await self._put_job(job)
        result: Dict[str, Any] = await asyncio.wait_for(fut, timeout=timeout_sec)
        return result

    async def submit_func(
        self,
        func: Callable[[Any, Any], Any],
        payload: Any,
        *,
        preferred_backends: List[str],
        required_capabilities: List[str],
        priority: int = 10,
        cache_key: Optional[str] = None,
        timeout_sec: float = 10.0,
    ) -> Dict[str, Any]:
        loop = asyncio.get_running_loop()
        fut: asyncio.Future = loop.create_future()

        job = ComputeJob(
            kind="direct_func",
            task_name=None,
            func=func,
            payload=payload,
            preferred_backends=preferred_backends,
            required_capabilities=required_capabilities,
            priority=priority,
            cache_key=cache_key,
            timeout_sec=timeout_sec,
            future=fut,
        )

        if self._metrics:
            self._metrics.on_submit()

        await self._put_job(job)
        result: Dict[str, Any] = await asyncio.wait_for(fut, timeout=timeout_sec)
        return result

    async def _worker_loop(self, worker_idx: int) -> None:
        if self._cpu_affinity:
            try:
                p = psutil.Process(os.getpid())
                p.cpu_affinity(self._cpu_affinity)
            except Exception:
                pass

        log.info("compute_worker_started", worker=worker_idx)

        while True:
            job = await self._get_job()
            try:
                await self._execute_job(job)
            finally:
                self._task_done()

    async def _execute_job(self, job: ComputeJob) -> None:
        t0 = time.perf_counter()
        try:
            if job.kind == "registered_task":
                backend_name, device, spec = compute_registry.select_for_task(job.task_name)
                func = spec.func
            else:
                backend_name, device, _ = compute_registry.select_for_task_name_free(
                    job.preferred_backends or ["cpu"],
                    job.required_capabilities or ["cpu"],
                )
                func = job.func

            if self.enable_cache and self._cache and job.cache_key:
                cached = self._cache.get(job.cache_key)
                if cached is not None:
                    log.info("compute_cache_hit", kind=job.kind)
                    if not job.future.done():
                        job.future.set_result({"result": cached, "latency_ms": 0.0})
                    return

            backend = backend_factory.get_or_create(backend_name, device)

            result = await asyncio.to_thread(func, job.payload, backend)

            if self.enable_cache and self._cache and job.cache_key:
                self._cache.put(job.cache_key, result)
                log.info("compute_cache_store", kind=job.kind)

            latency_ms = (time.perf_counter() - t0) * 1000.0
            if self._metrics:
                self._metrics.on_success(latency_ms)

            if not job.future.done():
                job.future.set_result({"result": result, "latency_ms": latency_ms})

        except Exception as e:
            if self._metrics:
                self._metrics.on_fail()
            log.exception("compute_job_failed", kind=job.kind)
            if not job.future.done():
                job.future.set_exception(e)


compute_manager = ComputeManager()
