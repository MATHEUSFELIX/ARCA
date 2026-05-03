from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from db import get_db_session
from repositories.user_repository import UserRepository
from repositories.workspace_repository import WorkspaceRepository
from services.auth_service import AuthService

router = APIRouter()
auth_service = AuthService()


class DevLoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=320)
    name: str = Field(default="ARCA User", min_length=1, max_length=120)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        email = value.strip().lower()
        if " " in email:
            raise ValueError("email cannot contain spaces")
        if email.count("@") != 1:
            raise ValueError("email must contain a single '@'")
        local_part, domain = email.split("@", 1)
        if not local_part or not domain:
            raise ValueError("email must have local and domain parts")
        return email


@router.post("/auth/dev-login")
async def dev_login(payload: DevLoginRequest, session: AsyncSession = Depends(get_db_session)):
    repo = UserRepository(session)
    user = await repo.get_or_create(email=str(payload.email), name=payload.name)
    token = auth_service.issue_access_token(sub=user.id, email=user.email, name=user.name)
    workspace_repo = WorkspaceRepository(session)
    memberships = await workspace_repo.list_for_user(user.id)
    workspaces = [
        {"id": m.workspace.id, "name": m.workspace.name, "role": m.role}
        for m in memberships
    ]
    default_workspace_id = workspaces[0]["id"] if workspaces else None
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user.id, "email": user.email, "name": user.name},
        "workspaces": workspaces,
        "default_workspace_id": default_workspace_id,
    }
