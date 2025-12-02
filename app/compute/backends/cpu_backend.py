import numpy as np
from .base import BaseMathBackend


class CPUBackend(BaseMathBackend):
    """NumPy 通用 CPU 后端"""

    def tensor(self, data):
        return np.asarray(data, dtype=np.float32)

    def as_numpy(self, data):
        return np.asarray(data, dtype=np.float32)

    def to_scalar(self, x):
        return float(np.asarray(x).reshape(-1)[0])

    def add(self, a, b):
        return a + b

    def sub(self, a, b):
        return a - b

    def mul(self, a, b):
        return a * b

    def div(self, a, b):
        return a / b

    def floor(self, x):
        return np.floor(x)

    def ceil(self, x):
        return np.ceil(x)

    def sqrt(self, x):
        return np.sqrt(x)

    def min(self, a, b):
        return np.minimum(a, b)

    def max(self, a, b):
        return np.maximum(a, b)

    def sum(self, x):
        return np.sum(x)

    def mean(self, x):
        return np.mean(x)

    def dot(self, a, b):
        return np.dot(a, b)

    def matmul(self, a, b):
        return np.matmul(a, b)
