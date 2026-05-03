from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from db import get_db_session
from dependencies.auth import get_current_user
from dependencies.workspace import require_min_role
from models.schemas import (
    ArtifactCreateRequest,
    ArtifactShareCreateResponse,
    ArtifactShareListItem,
    ArtifactSharedView,
    ArtifactSummary,
    ArtifactVersionSummary,
)
from repositories.artifact_repository import ArtifactRepository
from repositories.audit_repository import AuditRepository
from services.realtime import realtime_hub

router = APIRouter()


@router.get("/artifacts", response_model=list[ArtifactSummary])
async def artifacts_list(
    membership=Depends(require_min_role({"viewer", "editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> list[ArtifactSummary]:
    repo = ArtifactRepository(session)
    artifacts = await repo.list_for_workspace(membership.workspace_id)
    return [
        ArtifactSummary(id=a.id, name=a.name, kind=a.kind, workspaceId=a.workspace_id)
        for a in artifacts
    ]


@router.post("/artifacts", response_model=ArtifactSummary)
async def artifacts_create(
    payload: ArtifactCreateRequest,
    current_user=Depends(get_current_user),
    membership=Depends(require_min_role({"editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> ArtifactSummary:
    repo = ArtifactRepository(session)
    audit_repo = AuditRepository(session)
    workspace_id = payload.workspaceId or membership.workspace_id
    if workspace_id != membership.workspace_id:
        raise HTTPException(status_code=403, detail="Cannot create artifact outside active workspace")
    artifact = await repo.create_with_first_version(
        workspace_id=workspace_id,
        owner_id=current_user.id,
        name=payload.name,
        kind=payload.kind,
        html=payload.html,
        prompt_used=payload.promptUsed,
    )
    await audit_repo.log(
        workspace_id=workspace_id,
        actor_user_id=current_user.id,
        action="artifact.create",
        target_type="artifact",
        target_id=artifact.id,
        details=f"name={artifact.name};kind={artifact.kind}",
    )
    await realtime_hub.broadcast(
        workspace_id,
        {
            "type": "artifact.created",
            "artifactId": artifact.id,
            "name": artifact.name,
            "kind": artifact.kind,
            "actorUserId": current_user.id,
        },
    )
    return ArtifactSummary(
        id=artifact.id, name=artifact.name, kind=artifact.kind, workspaceId=artifact.workspace_id
    )


@router.get("/artifacts/{artifact_id}/versions", response_model=list[ArtifactVersionSummary])
async def artifact_versions(
    artifact_id: str,
    membership=Depends(require_min_role({"viewer", "editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> list[ArtifactVersionSummary]:
    repo = ArtifactRepository(session)
    artifact = await repo.get_artifact(artifact_id)
    if artifact is None or artifact.workspace_id != membership.workspace_id:
        raise HTTPException(status_code=404, detail="Artifact not found")
    versions = await repo.list_versions(artifact_id)
    return [
        ArtifactVersionSummary(
            id=v.id,
            createdAt=v.created_at.replace(tzinfo=timezone.utc).isoformat(),
            promptUsed=v.prompt_used,
        )
        for v in versions
    ]


@router.post("/artifacts/{artifact_id}/restore/{version_id}", response_model=ArtifactVersionSummary)
async def restore_artifact_version(
    artifact_id: str,
    version_id: str,
    current_user=Depends(get_current_user),
    membership=Depends(require_min_role({"editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> ArtifactVersionSummary:
    repo = ArtifactRepository(session)
    audit_repo = AuditRepository(session)
    artifact = await repo.get_artifact(artifact_id)
    if artifact is None or artifact.workspace_id != membership.workspace_id:
        raise HTTPException(status_code=404, detail="Artifact not found")
    restored = await repo.restore_version(
        artifact_id=artifact_id, version_id=version_id, actor_prompt=current_user.email
    )
    if restored is None:
        raise HTTPException(status_code=404, detail="Version not found")
    await audit_repo.log(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        action="artifact.version.restore",
        target_type="artifact_version",
        target_id=restored.id,
        details=f"artifact_id={artifact_id};source_version={version_id}",
    )
    await realtime_hub.broadcast(
        membership.workspace_id,
        {
            "type": "artifact.version.restored",
            "artifactId": artifact_id,
            "restoredVersionId": restored.id,
            "sourceVersionId": version_id,
            "actorUserId": current_user.id,
        },
    )
    return ArtifactVersionSummary(
        id=restored.id,
        createdAt=restored.created_at.replace(tzinfo=timezone.utc).isoformat(),
        promptUsed=restored.prompt_used,
    )


def _share_expired(share) -> bool:
    return share.expires_at.replace(tzinfo=timezone.utc) < datetime.now(tz=timezone.utc)


@router.get("/artifacts/{artifact_id}/shares", response_model=list[ArtifactShareListItem])
async def list_artifact_shares(
    artifact_id: str,
    membership=Depends(require_min_role({"viewer", "editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> list[ArtifactShareListItem]:
    repo = ArtifactRepository(session)
    artifact = await repo.get_artifact(artifact_id)
    if artifact is None or artifact.workspace_id != membership.workspace_id:
        raise HTTPException(status_code=404, detail="Artifact not found")
    shares = await repo.list_shares_for_artifact(artifact_id)
    return [
        ArtifactShareListItem(
            shareId=s.id,
            shareUrl=f"/shared/{s.token}",
            expiresAt=s.expires_at.replace(tzinfo=timezone.utc).isoformat(),
            revoked=s.revoked,
            expired=_share_expired(s),
            createdAt=s.created_at.replace(tzinfo=timezone.utc).isoformat(),
        )
        for s in shares
    ]


@router.delete("/artifacts/{artifact_id}/shares", status_code=204)
async def revoke_all_artifact_shares(
    artifact_id: str,
    current_user=Depends(get_current_user),
    membership=Depends(require_min_role({"editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    repo = ArtifactRepository(session)
    audit_repo = AuditRepository(session)
    artifact = await repo.get_artifact(artifact_id)
    if artifact is None or artifact.workspace_id != membership.workspace_id:
        raise HTTPException(status_code=404, detail="Artifact not found")
    revoked_ids = await repo.revoke_all_unrevoked(artifact_id)
    if not revoked_ids:
        return
    await audit_repo.log(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        action="artifact.share.revoke_all",
        target_type="artifact",
        target_id=artifact_id,
        details=f"count={len(revoked_ids)};share_ids={','.join(revoked_ids)}",
    )
    await realtime_hub.broadcast(
        membership.workspace_id,
        {
            "type": "artifact.share.revoke_all",
            "artifactId": artifact_id,
            "revokedCount": len(revoked_ids),
            "actorUserId": current_user.id,
        },
    )


@router.post("/artifacts/{artifact_id}/share", response_model=ArtifactShareCreateResponse)
async def create_artifact_share(
    artifact_id: str,
    current_user=Depends(get_current_user),
    membership=Depends(require_min_role({"editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> ArtifactShareCreateResponse:
    repo = ArtifactRepository(session)
    audit_repo = AuditRepository(session)
    artifact = await repo.get_artifact(artifact_id)
    if artifact is None or artifact.workspace_id != membership.workspace_id:
        raise HTTPException(status_code=404, detail="Artifact not found")
    token = str(uuid4())
    share = await repo.create_share(
        artifact_id=artifact_id, created_by_user_id=current_user.id, token=token, ttl_hours=24
    )
    await audit_repo.log(
        workspace_id=membership.workspace_id,
        actor_user_id=current_user.id,
        action="artifact.share.create",
        target_type="artifact_share",
        target_id=share.id,
        details=f"artifact_id={artifact_id};expires_at={share.expires_at.isoformat()}",
    )
    await realtime_hub.broadcast(
        membership.workspace_id,
        {
            "type": "artifact.share.created",
            "artifactId": artifact_id,
            "shareId": share.id,
            "expiresAt": share.expires_at.isoformat(),
            "actorUserId": current_user.id,
        },
    )
    return ArtifactShareCreateResponse(
        shareId=share.id,
        token=share.token,
        shareUrl=f"/shared/{share.token}",
        expiresAt=share.expires_at.replace(tzinfo=timezone.utc).isoformat(),
    )


@router.delete("/artifacts/{artifact_id}/shares/{share_id}", status_code=204)
async def revoke_artifact_share(
    artifact_id: str,
    share_id: str,
    current_user=Depends(get_current_user),
    membership=Depends(require_min_role({"editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> None:
    repo = ArtifactRepository(session)
    audit_repo = AuditRepository(session)
    artifact = await repo.get_artifact(artifact_id)
    if artifact is None or artifact.workspace_id != membership.workspace_id:
        raise HTTPException(status_code=404, detail="Artifact not found")
    exists, revoked_now = await repo.revoke_share(artifact_id, share_id)
    if not exists:
        raise HTTPException(status_code=404, detail="Share not found")
    if revoked_now:
        await audit_repo.log(
            workspace_id=membership.workspace_id,
            actor_user_id=current_user.id,
            action="artifact.share.revoke",
            target_type="artifact_share",
            target_id=share_id,
            details=f"artifact_id={artifact_id}",
        )
        await realtime_hub.broadcast(
            membership.workspace_id,
            {
                "type": "artifact.share.revoked",
                "artifactId": artifact_id,
                "shareId": share_id,
                "actorUserId": current_user.id,
            },
        )


@router.get("/shared/{token}", response_model=ArtifactSharedView)
async def get_shared_artifact(token: str, session: AsyncSession = Depends(get_db_session)):
    repo = ArtifactRepository(session)
    share = await repo.get_valid_share(token)
    if share is None:
        raise HTTPException(status_code=404, detail="Share token not found or expired")
    versions = share.artifact.versions
    if not versions:
        raise HTTPException(status_code=404, detail="Artifact has no versions")
    latest = sorted(versions, key=lambda v: v.created_at)[-1]
    return ArtifactSharedView(
        artifactId=share.artifact.id,
        name=share.artifact.name,
        kind=share.artifact.kind,
        html=latest.html,
        versionId=latest.id,
    )
