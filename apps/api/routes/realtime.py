from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from db import SessionLocal
from repositories.workspace_repository import WorkspaceRepository
from services.auth_service import AuthService
from services.realtime import realtime_hub

router = APIRouter()
auth_service = AuthService()


@router.websocket("/ws/workspaces/{workspace_id}")
async def workspace_feed(websocket: WebSocket, workspace_id: str):
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4401, reason="Missing token")
        return

    try:
        payload = auth_service.verify_token(token)
        user_id = payload.get("sub")
        if not user_id:
            await websocket.close(code=4401, reason="Invalid token")
            return
    except Exception:  # noqa: BLE001
        await websocket.close(code=4401, reason="Invalid token")
        return

    async with SessionLocal() as session:  # type: AsyncSession
        repo = WorkspaceRepository(session)
        membership = await repo.get_membership(workspace_id=workspace_id, user_id=user_id)
        if membership is None:
            await websocket.close(code=4403, reason="Not a member of workspace")
            return

    await realtime_hub.connect(workspace_id, websocket)
    try:
        while True:
            # Keep-alive read; we do not require client messages.
            await websocket.receive_text()
    except WebSocketDisconnect:
        await realtime_hub.disconnect(workspace_id, websocket)
