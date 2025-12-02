from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any
import numpy as np


class BaseMathBackend(ABC):
    """统一数学运算抽象接口"""

    @abstractmethod
    def tensor(self, data: Any):
        ...

    @abstractmethod
    def as_numpy(self, data: Any) -> np.ndarray:
        ...

    @abstractmethod
    def to_scalar(self, x: Any) -> float:
        ...

    @abstractmethod
    def add(self, a, b):
        ...

    @abstractmethod
    def sub(self, a, b):
        ...

    @abstractmethod
    def mul(self, a, b):
        ...

    @abstractmethod
    def div(self, a, b):
        ...

    @abstractmethod
    def floor(self, x):
        ...

    @abstractmethod
    def ceil(self, x):
        ...

    @abstractmethod
    def sqrt(self, x):
        ...

    @abstractmethod
    def min(self, a, b):
        ...

    @abstractmethod
    def max(self, a, b):
        ...

    @abstractmethod
    def sum(self, x):
        ...

    @abstractmethod
    def mean(self, x):
        ...

    @abstractmethod
    def dot(self, a, b):
        ...

    @abstractmethod
    def matmul(self, a, b):
        ...
