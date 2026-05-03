from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from db import get_db_session
from dependencies.workspace import require_min_role
from repositories.audit_repository import AuditRepository

router = APIRouter()


@router.get("/audit-logs")
async def list_audit_logs(
    action: str | None = None,
    targetType: str | None = None,
    page: int = 1,
    pageSize: int = 20,
    membership=Depends(require_min_role({"viewer", "editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
):
    repo = AuditRepository(session)
    page_size = min(max(pageSize, 1), 100)
    page_num = max(page, 1)
    entries, total = await repo.list_for_workspace(
        membership.workspace_id,
        action=action,
        target_type=targetType,
        page=page_num,
        page_size=page_size,
    )
    return {
        "items": [
            {
                "id": entry.id,
                "workspaceId": entry.workspace_id,
                "actorUserId": entry.actor_user_id,
                "action": entry.action,
                "targetType": entry.target_type,
                "targetId": entry.target_id,
                "details": entry.details,
                "createdAt": entry.created_at.isoformat(),
            }
            for entry in entries
        ],
        "page": page_num,
        "pageSize": page_size,
        "total": total,
        "totalPages": max((total + page_size - 1) // page_size, 1),
    }
