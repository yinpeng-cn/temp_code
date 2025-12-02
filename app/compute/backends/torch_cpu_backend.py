import numpy as np
import torch

from .base import BaseMathBackend


class TorchCPUBackend(BaseMathBackend):
    def __init__(self) -> None:
        self.dev = torch.device("cpu")

    def tensor(self, data):
        return torch.tensor(data, dtype=torch.float32, device=self.dev)

    def as_numpy(self, data):
        return data.detach().cpu().numpy()

    def to_scalar(self, x):
        return float(self.as_numpy(x).reshape(-1)[0])

    def add(self, a, b):
        return a + b

    def sub(self, a, b):
        return a - b

    def mul(self, a, b):
        return a * b

    def div(self, a, b):
        return a / b

    def floor(self, x):
        return torch.floor(x)

    def ceil(self, x):
        return torch.ceil(x)

    def sqrt(self, x):
        return torch.sqrt(x)

    def min(self, a, b):
        return torch.minimum(a, b)

    def max(self, a, b):
        return torch.maximum(a, b)

    def sum(self, x):
        return torch.sum(x)

    def mean(self, x):
        return torch.mean(x)

    def dot(self, a, b):
        return torch.dot(a, b)

    def matmul(self, a, b):
        return torch.matmul(a, b)
