from __future__ import annotations

import csv
import io
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import uuid4


class UploadDatasetStore:
    def __init__(self) -> None:
        self._datasets_by_workspace: dict[str, list[dict[str, Any]]] = {}

    def list_datasets(self, workspace_id: str) -> list[dict[str, Any]]:
        return list(self._datasets_by_workspace.get(workspace_id, []))

    def get_dataset(self, workspace_id: str, dataset_id: str) -> dict[str, Any] | None:
        for item in self._datasets_by_workspace.get(workspace_id, []):
            if item["id"] == dataset_id:
                return item
        return None

    def latest_dataset(self, workspace_id: str) -> dict[str, Any] | None:
        datasets = self._datasets_by_workspace.get(workspace_id, [])
        if not datasets:
            return None
        return datasets[-1]

    def add_dataset(
        self,
        workspace_id: str,
        filename: str,
        content_type: str | None,
        content: bytes,
    ) -> dict[str, Any]:
        extension = Path(filename).suffix.lower()
        preview = self._build_preview(extension=extension, content=content)
        item = {
            "id": uuid4().hex,
            "fileName": filename,
            "contentType": content_type or "application/octet-stream",
            "sizeBytes": len(content),
            "format": extension[1:] if extension.startswith(".") else (extension or "bin"),
            "uploadedAt": datetime.utcnow().isoformat(),
            "preview": preview,
        }
        self._datasets_by_workspace.setdefault(workspace_id, []).append(item)
        return item

    def _build_preview(self, extension: str, content: bytes) -> dict[str, Any]:
        if extension in {".csv", ".tsv"}:
            delimiter = "," if extension == ".csv" else "\t"
            return self._preview_table(content, delimiter=delimiter)
        if extension in {".txt", ".log"}:
            text = content.decode("utf-8", errors="replace")
            lines = [line for line in text.splitlines()[:25]]
            return {"type": "text", "lines": lines}
        if extension == ".json":
            return self._preview_json(content)
        if extension == ".jsonl":
            return self._preview_jsonl(content)
        if extension == ".parquet":
            return self._preview_parquet(content)
        return {
            "type": "binary",
            "message": f"Preview not available for extension '{extension or 'unknown'}'.",
        }

    def _preview_table(self, content: bytes, delimiter: str) -> dict[str, Any]:
        text = content.decode("utf-8", errors="replace")
        reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
        rows = [row for _, row in zip(range(25), reader)]
        return {
            "type": "table",
            "columns": reader.fieldnames or [],
            "rows": rows,
            "rowCountPreview": len(rows),
        }

    def _preview_json(self, content: bytes) -> dict[str, Any]:
        try:
            payload = json.loads(content.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            return {"type": "json", "error": "Invalid JSON file."}
        if isinstance(payload, list):
            rows = payload[:25]
        else:
            rows = [payload]
        return {"type": "json", "rows": rows, "rowCountPreview": len(rows)}

    def _preview_jsonl(self, content: bytes) -> dict[str, Any]:
        rows: list[Any] = []
        for line in content.decode("utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                rows.append({"raw": line})
            if len(rows) >= 25:
                break
        return {"type": "jsonl", "rows": rows, "rowCountPreview": len(rows)}

    def _preview_parquet(self, content: bytes) -> dict[str, Any]:
        try:
            import pyarrow.parquet as pq
        except Exception:
            return {
                "type": "parquet",
                "warning": "pyarrow is not installed; parquet preview unavailable.",
            }
        try:
            table = pq.read_table(io.BytesIO(content))
            sampled = table.slice(0, 25)
            return {
                "type": "parquet",
                "columns": table.column_names,
                "rows": sampled.to_pylist(),
                "rowCountPreview": sampled.num_rows,
                "rowCountTotal": table.num_rows,
            }
        except Exception as exc:  # noqa: BLE001
            return {"type": "parquet", "error": f"Could not parse parquet: {exc}"}


upload_dataset_store = UploadDatasetStore()
