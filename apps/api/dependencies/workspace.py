from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from db import get_db_session
from dependencies.auth import get_current_user
from repositories.workspace_repository import WorkspaceRepository


async def get_workspace_membership(
    x_workspace_id: str | None = Header(default=None),
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
):
    if not x_workspace_id:
        raise HTTPException(status_code=400, detail="Missing X-Workspace-Id header")

    repo = WorkspaceRepository(session)
    membership = await repo.get_membership(workspace_id=x_workspace_id, user_id=current_user.id)
    if membership is None:
        raise HTTPException(status_code=403, detail="User is not a member of this workspace")
    return membership


def require_min_role(allowed: set[str]):
    async def _role_guard(membership=Depends(get_workspace_membership)):
        if membership.role not in allowed:
            raise HTTPException(status_code=403, detail="Insufficient workspace role")
        return membership

    return _role_guard
