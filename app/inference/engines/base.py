from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseInferEngine(ABC):
    """推理引擎抽象基类"""

    def __init__(self, device_id: str) -> None:
        self.device_id = device_id

    @abstractmethod
    def load_model(self, model_path: str) -> None:
        """加载模型到指定设备"""
        ...

    @abstractmethod
    async def infer(self, data: Any) -> Dict[str, Any]:
        """执行一次推理"""
        ...
