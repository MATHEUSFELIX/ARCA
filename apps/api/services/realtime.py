import asyncio
from collections import defaultdict
from collections.abc import Iterable

from fastapi import WebSocket


class WorkspaceRealtimeHub:
    def __init__(self) -> None:
        self._connections: dict[str, set[WebSocket]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def connect(self, workspace_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections[workspace_id].add(websocket)

    async def disconnect(self, workspace_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            if workspace_id in self._connections and websocket in self._connections[workspace_id]:
                self._connections[workspace_id].remove(websocket)
                if not self._connections[workspace_id]:
                    del self._connections[workspace_id]

    async def broadcast(self, workspace_id: str, message: dict) -> None:
        targets: Iterable[WebSocket] = list(self._connections.get(workspace_id, set()))
        to_remove: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_json(message)
            except Exception:  # noqa: BLE001
                to_remove.append(ws)
        if to_remove:
            async with self._lock:
                for ws in to_remove:
                    self._connections[workspace_id].discard(ws)


realtime_hub = WorkspaceRealtimeHub()
