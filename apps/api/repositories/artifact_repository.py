from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.db_models import Artifact, ArtifactShare, ArtifactVersion


class ArtifactRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_workspace(self, workspace_id: str) -> list[Artifact]:
        stmt = (
            select(Artifact)
            .where(Artifact.workspace_id == workspace_id)
            .options(selectinload(Artifact.versions))
            .order_by(Artifact.updated_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().unique().all())

    async def create_with_first_version(
        self,
        *,
        workspace_id: str,
        owner_id: str,
        name: str,
        kind: str,
        html: str,
        prompt_used: str,
    ) -> Artifact:
        artifact = Artifact(workspace_id=workspace_id, owner_id=owner_id, name=name, kind=kind)
        self.session.add(artifact)
        await self.session.flush()

        version = ArtifactVersion(
            artifact_id=artifact.id,
            html=html,
            prompt_used=prompt_used,
        )
        self.session.add(version)
        await self.session.commit()
        await self.session.refresh(artifact)
        return artifact

    async def get_artifact(self, artifact_id: str) -> Artifact | None:
        stmt = (
            select(Artifact)
            .where(Artifact.id == artifact_id)
            .options(selectinload(Artifact.versions))
            .options(selectinload(Artifact.shares))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_version(self, artifact_id: str, html: str, prompt_used: str) -> ArtifactVersion:
        version = ArtifactVersion(artifact_id=artifact_id, html=html, prompt_used=prompt_used)
        self.session.add(version)
        await self.session.commit()
        await self.session.refresh(version)
        return version

    async def list_versions(self, artifact_id: str) -> list[ArtifactVersion]:
        stmt = (
            select(ArtifactVersion)
            .where(ArtifactVersion.artifact_id == artifact_id)
            .order_by(ArtifactVersion.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def restore_version(self, artifact_id: str, version_id: str, actor_prompt: str) -> ArtifactVersion | None:
        stmt = select(ArtifactVersion).where(
            ArtifactVersion.id == version_id, ArtifactVersion.artifact_id == artifact_id
        )
        result = await self.session.execute(stmt)
        source_version = result.scalar_one_or_none()
        if source_version is None:
            return None

        restored = ArtifactVersion(
            artifact_id=artifact_id,
            html=source_version.html,
            prompt_used=f"restore:{version_id} by {actor_prompt}",
        )
        self.session.add(restored)
        await self.session.commit()
        await self.session.refresh(restored)
        return restored

    async def create_share(self, artifact_id: str, created_by_user_id: str, token: str, ttl_hours: int = 24) -> ArtifactShare:
        share = ArtifactShare(
            artifact_id=artifact_id,
            created_by_user_id=created_by_user_id,
            token=token,
            expires_at=datetime.now(tz=timezone.utc) + timedelta(hours=ttl_hours),
            revoked=False,
        )
        self.session.add(share)
        await self.session.commit()
        await self.session.refresh(share)
        return share

    async def list_shares_for_artifact(self, artifact_id: str) -> list[ArtifactShare]:
        stmt = (
            select(ArtifactShare)
            .where(ArtifactShare.artifact_id == artifact_id)
            .order_by(ArtifactShare.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def revoke_all_unrevoked(self, artifact_id: str) -> list[str]:
        """Sets revoked=True on all rows for artifact that were not revoked. Returns ids updated."""
        stmt = select(ArtifactShare).where(
            ArtifactShare.artifact_id == artifact_id,
            ArtifactShare.revoked.is_(False),
        )
        result = await self.session.execute(stmt)
        shares = list(result.scalars().all())
        ids: list[str] = []
        for s in shares:
            s.revoked = True
            ids.append(s.id)
        if ids:
            await self.session.commit()
        return ids

    async def revoke_share(self, artifact_id: str, share_id: str) -> tuple[bool, bool]:
        """Returns (share_exists, revoked_now). If share_exists and not revoked_now, it was already revoked."""
        stmt = select(ArtifactShare).where(
            ArtifactShare.id == share_id,
            ArtifactShare.artifact_id == artifact_id,
        )
        result = await self.session.execute(stmt)
        share = result.scalar_one_or_none()
        if share is None:
            return (False, False)
        if share.revoked:
            return (True, False)
        share.revoked = True
        await self.session.commit()
        return (True, True)

    async def get_valid_share(self, token: str) -> ArtifactShare | None:
        stmt = (
            select(ArtifactShare)
            .where(ArtifactShare.token == token)
            .where(ArtifactShare.revoked.is_(False))
            .options(selectinload(ArtifactShare.artifact).selectinload(Artifact.versions))
        )
        result = await self.session.execute(stmt)
        share = result.scalar_one_or_none()
        if share is None:
            return None
        if share.expires_at.replace(tzinfo=timezone.utc) < datetime.now(tz=timezone.utc):
            return None
        return share
