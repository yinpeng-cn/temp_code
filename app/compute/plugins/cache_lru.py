from __future__ import annotations

from collections import OrderedDict
from typing import Any, Optional


class LRUCachePlugin:
    def __init__(self, max_size: int = 512) -> None:
        self.max_size = max_size
        self._data: "OrderedDict[str, Any]" = OrderedDict()

    def get(self, key: str) -> Optional[Any]:
        if key not in self._data:
            return None
        value = self._data.pop(key)
        self._data[key] = value
        return value

    def put(self, key: str, value: Any) -> None:
        if key in self._data:
            self._data.pop(key)
        self._data[key] = value
        if len(self._data) > self.max_size:
            self._data.popitem(last=False)
