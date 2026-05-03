from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db_models import AuditLog


class AuditRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def log(
        self,
        *,
        workspace_id: str,
        actor_user_id: str,
        action: str,
        target_type: str,
        target_id: str,
        details: str = "",
    ) -> AuditLog:
        entry = AuditLog(
            workspace_id=workspace_id,
            actor_user_id=actor_user_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details,
        )
        self.session.add(entry)
        await self.session.commit()
        await self.session.refresh(entry)
        return entry

    async def list_for_workspace(
        self,
        workspace_id: str,
        *,
        action: str | None = None,
        target_type: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[AuditLog], int]:
        filters = [AuditLog.workspace_id == workspace_id]
        if action:
            filters.append(AuditLog.action == action)
        if target_type:
            filters.append(AuditLog.target_type == target_type)

        base_stmt: Select = select(AuditLog).where(*filters)
        count_stmt = select(func.count(AuditLog.id)).where(*filters)

        offset = max(page - 1, 0) * page_size
        data_stmt = base_stmt.order_by(AuditLog.created_at.desc()).offset(offset).limit(page_size)

        count_result = await self.session.execute(count_stmt)
        total = int(count_result.scalar() or 0)

        data_result = await self.session.execute(data_stmt)
        items = list(data_result.scalars().all())
        return items, total
