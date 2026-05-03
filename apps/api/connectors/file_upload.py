from typing import Any

from connectors.base import BaseConnector
from services.upload_dataset_store import upload_dataset_store


class FileUploadConnector(BaseConnector):
    name = "file_upload"

    async def fetch(self, params: dict[str, Any]) -> dict[str, Any]:
        workspace_id = str(params.get("workspace_id", "")).strip()
        if not workspace_id:
            raise ValueError("workspace_id is required for file_upload connector.")

        dataset_id = str(params.get("datasetId", "")).strip()
        if dataset_id:
            dataset = upload_dataset_store.get_dataset(workspace_id, dataset_id)
            if dataset is None:
                raise ValueError(f"Uploaded dataset '{dataset_id}' was not found.")
            return self._base_response({"dataset": dataset})

        latest = upload_dataset_store.latest_dataset(workspace_id)
        if latest is None:
            raise ValueError("No uploaded dataset available for this workspace.")
        return self._base_response({"dataset": latest})

    def validate(self, params: dict[str, Any]) -> bool:
        return bool(str(params.get("workspace_id", "")).strip())

    def schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "datasetId": {"type": "string"},
            },
            "required": [],
        }
