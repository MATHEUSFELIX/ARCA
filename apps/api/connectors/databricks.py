from typing import Any

from connectors.base import BaseConnector


class DatabricksConnector(BaseConnector):
    name = "databricks"

    async def fetch(self, params: dict[str, Any]) -> dict[str, Any]:
        # Stub data for MVP; replace with SQL Warehouse API in production.
        sample = {
            "monthlyRevenue": [120, 132, 141, 158, 176, 201],
            "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
        }
        return self._base_response(sample)

    def validate(self, params: dict[str, Any]) -> bool:
        return True

    def schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
            },
        }
