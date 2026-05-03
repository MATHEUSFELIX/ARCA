from fastapi import Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from db import get_db_session
from repositories.user_repository import UserRepository
from services.auth_service import AuthService

auth_service = AuthService()


async def get_current_user(
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db_session),
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")

    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = auth_service.verify_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    user_id = payload.get("sub")
    email = payload.get("email")
    name = payload.get("name") or "ARCA User"
    if not user_id or not email:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    repo = UserRepository(session)
    user = await repo.get_or_create(email=email, name=name)
    return user
