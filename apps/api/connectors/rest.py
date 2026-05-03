from typing import Any

from connectors.base import BaseConnector


class RestConnector(BaseConnector):
    name = "rest"

    async def fetch(self, params: dict[str, Any]) -> dict[str, Any]:
        # Stub data for MVP; replace with httpx REST call in production.
        sample = {
            "topClients": [
                {"name": "Cliente A", "value": 44},
                {"name": "Cliente B", "value": 28},
                {"name": "Cliente C", "value": 19},
            ]
        }
        return self._base_response(sample)

    def validate(self, params: dict[str, Any]) -> bool:
        return True

    def schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "url": {"type": "string", "format": "uri"},
                "method": {"type": "string", "enum": ["GET", "POST"]},
            },
        }
