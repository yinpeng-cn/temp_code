from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Tuple


@dataclass(order=True)
class PriorityJobWrapper:
    sort_index: Tuple[int, float, int] = field(init=False, repr=False)
    priority: int
    created_at: float
    seq: int
    job: Any = field(compare=False)

    def __post_init__(self) -> None:
        self.sort_index = (self.priority, self.created_at, self.seq)


class PriorityQueuePlugin:
    def __init__(self) -> None:
        self._queue: "asyncio.PriorityQueue[PriorityJobWrapper]" = asyncio.PriorityQueue()
        self._seq = 0

    async def put(self, job: Any, priority: int) -> None:
        self._seq += 1
        wrapper = PriorityJobWrapper(
            priority=priority,
            created_at=time.perf_counter(),
            seq=self._seq,
            job=job,
        )
        await self._queue.put(wrapper)

    async def get(self) -> Any:
        wrapper = await self._queue.get()
        return wrapper.job

    def task_done(self) -> None:
        self._queue.task_done()

    def qsize(self) -> int:
        return self._queue.qsize()
