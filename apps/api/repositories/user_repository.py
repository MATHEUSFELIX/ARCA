from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db_models import User, Workspace, WorkspaceMember


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_or_create(self, *, email: str, name: str) -> User:
        user = await self.get_by_email(email)
        if user is not None:
            return user

        user = User(email=email, name=name)
        self.session.add(user)
        await self.session.flush()

        # Each user gets a personal workspace by default.
        workspace = Workspace(name=f"{name} Workspace", owner_id=user.id)
        self.session.add(workspace)
        await self.session.flush()
        membership = WorkspaceMember(workspace_id=workspace.id, user_id=user.id, role="admin")
        self.session.add(membership)

        await self.session.commit()
        await self.session.refresh(user)
        return user
