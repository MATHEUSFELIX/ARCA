from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from db import get_db_session
from dependencies.auth import get_current_user
from dependencies.workspace import require_min_role
from models.schemas import (
    WorkspaceCreateRequest,
    WorkspaceMemberInviteRequest,
    WorkspaceMemberRoleUpdateRequest,
    WorkspaceMemberSummary,
    WorkspaceSummary,
)
from repositories.workspace_repository import WorkspaceRepository
from repositories.audit_repository import AuditRepository
from services.realtime import realtime_hub

router = APIRouter()


@router.get("/workspaces", response_model=list[WorkspaceSummary])
async def list_workspaces(
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[WorkspaceSummary]:
    repo = WorkspaceRepository(session)
    memberships = await repo.list_for_user(current_user.id)
    return [
        WorkspaceSummary(id=m.workspace.id, name=m.workspace.name, role=m.role) for m in memberships
    ]


@router.post("/workspaces", response_model=WorkspaceSummary)
async def create_workspace(
    payload: WorkspaceCreateRequest,
    current_user=Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> WorkspaceSummary:
    repo = WorkspaceRepository(session)
    audit_repo = AuditRepository(session)
    workspace = await repo.create_workspace(owner_id=current_user.id, name=payload.name)
    await audit_repo.log(
        workspace_id=workspace.id,
        actor_user_id=current_user.id,
        action="workspace.create",
        target_type="workspace",
        target_id=workspace.id,
        details=f"name={workspace.name}",
    )
    return WorkspaceSummary(id=workspace.id, name=workspace.name, role="admin")


@router.get("/workspaces/members", response_model=list[WorkspaceMemberSummary])
async def list_workspace_members(
    membership=Depends(require_min_role({"viewer", "editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> list[WorkspaceMemberSummary]:
    repo = WorkspaceRepository(session)
    workspace = await repo.get_workspace(membership.workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    members = await repo.list_members(membership.workspace_id)
    return [
        WorkspaceMemberSummary(
            id=m.user.id,
            email=m.user.email,
            name=m.user.name,
            role=m.role,
            isOwner=m.user.id == workspace.owner_id,
        )
        for m in members
    ]


@router.post("/workspaces/members", response_model=WorkspaceMemberSummary)
async def add_workspace_member(
    payload: WorkspaceMemberInviteRequest,
    membership=Depends(require_min_role({"admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> WorkspaceMemberSummary:
    repo = WorkspaceRepository(session)
    audit_repo = AuditRepository(session)
    workspace = await repo.get_workspace(membership.workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    user = await repo.upsert_user(email=payload.email, name=payload.name)
    existing = await repo.get_membership(membership.workspace_id, user.id)
    if existing is not None:
        raise HTTPException(status_code=409, detail="User already in workspace")
    created = await repo.add_member(membership.workspace_id, user.id, payload.role)
    await audit_repo.log(
        workspace_id=membership.workspace_id,
        actor_user_id=membership.user_id,
        action="workspace.member.add",
        target_type="workspace_member",
        target_id=created.id,
        details=f"user_id={user.id};role={created.role}",
    )
    await realtime_hub.broadcast(
        membership.workspace_id,
        {
            "type": "workspace.member.added",
            "userId": user.id,
            "email": user.email,
            "role": created.role,
            "actorUserId": membership.user_id,
        },
    )
    return WorkspaceMemberSummary(
        id=user.id,
        email=user.email,
        name=user.name,
        role=created.role,
        isOwner=user.id == workspace.owner_id,
    )


@router.patch("/workspaces/members/{user_id}", response_model=WorkspaceMemberSummary)
async def update_workspace_member_role(
    user_id: str,
    payload: WorkspaceMemberRoleUpdateRequest,
    membership=Depends(require_min_role({"admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> WorkspaceMemberSummary:
    repo = WorkspaceRepository(session)
    audit_repo = AuditRepository(session)
    workspace = await repo.get_workspace(membership.workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    member = await repo.get_membership(membership.workspace_id, user_id)
    if member is None:
        raise HTTPException(status_code=404, detail="Workspace member not found")
    if member.user_id == membership.user_id and payload.role != "admin":
        raise HTTPException(status_code=400, detail="Cannot downgrade your own admin role")
    if member.user_id == workspace.owner_id and payload.role != "admin":
        raise HTTPException(status_code=400, detail="Workspace owner must remain admin")
    if member.role == "admin" and payload.role != "admin":
        admin_count = await repo.count_admins(membership.workspace_id)
        if admin_count <= 1:
            raise HTTPException(status_code=400, detail="Workspace must keep at least one admin")
    updated = await repo.update_member_role(member, payload.role)
    await audit_repo.log(
        workspace_id=membership.workspace_id,
        actor_user_id=membership.user_id,
        action="workspace.member.update",
        target_type="workspace_member",
        target_id=updated.id,
        details=f"user_id={updated.user_id};role={updated.role}",
    )
    await realtime_hub.broadcast(
        membership.workspace_id,
        {
            "type": "workspace.member.updated",
            "memberId": updated.id,
            "userId": updated.user_id,
            "role": updated.role,
            "actorUserId": membership.user_id,
        },
    )
    return WorkspaceMemberSummary(
        id=updated.user.id,
        email=updated.user.email,
        name=updated.user.name,
        role=updated.role,
        isOwner=updated.user.id == workspace.owner_id,
    )


@router.delete("/workspaces/members/{user_id}", status_code=204)
async def remove_workspace_member(
    user_id: str,
    membership=Depends(require_min_role({"admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    repo = WorkspaceRepository(session)
    audit_repo = AuditRepository(session)
    workspace = await repo.get_workspace(membership.workspace_id)
    if workspace is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    member = await repo.get_membership(membership.workspace_id, user_id)
    if member is None:
        raise HTTPException(status_code=404, detail="Workspace member not found")
    if member.user_id == membership.user_id:
        raise HTTPException(status_code=400, detail="Cannot remove your own membership")
    if member.user_id == workspace.owner_id:
        raise HTTPException(status_code=400, detail="Cannot remove workspace owner")
    if member.role == "admin":
        admin_count = await repo.count_admins(membership.workspace_id)
        if admin_count <= 1:
            raise HTTPException(status_code=400, detail="Workspace must keep at least one admin")
    removed_member_id = member.id
    removed_user_id = member.user_id
    await repo.remove_member(member)
    await audit_repo.log(
        workspace_id=membership.workspace_id,
        actor_user_id=membership.user_id,
        action="workspace.member.remove",
        target_type="workspace_member",
        target_id=removed_member_id,
        details=f"user_id={removed_user_id}",
    )
    await realtime_hub.broadcast(
        membership.workspace_id,
        {
            "type": "workspace.member.removed",
            "memberId": removed_member_id,
            "userId": removed_user_id,
            "actorUserId": membership.user_id,
        },
    )
