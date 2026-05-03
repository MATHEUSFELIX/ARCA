from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any


class BaseConnector(ABC):
    name: str

    @abstractmethod
    async def fetch(self, params: dict[str, Any]) -> dict[str, Any]:
        ...

    @abstractmethod
    def validate(self, params: dict[str, Any]) -> bool:
        ...

    @abstractmethod
    def schema(self) -> dict[str, Any]:
        ...

    def _base_response(self, data: Any) -> dict[str, Any]:
        return {
            "source": self.name,
            "data": data,
            "fetchedAt": datetime.utcnow().isoformat(),
        }
