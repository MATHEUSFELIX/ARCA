from typing import Any

from pydantic import BaseModel, Field


class GenerateDashboardRequest(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=2000)
    connectors: list[str] = Field(default_factory=list)
    connectorParams: dict[str, dict[str, Any]] = Field(default_factory=dict)


class GenerateSlidesRequest(BaseModel):
    outline: str = Field(..., min_length=1, max_length=2000)
    designSystem: dict | None = None


class GenerationResponse(BaseModel):
    html: str
    model: str
    fallbackUsed: bool


class ArtifactCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    kind: str = Field(..., pattern="^(dashboard|slides)$")
    html: str = Field(..., min_length=1)
    promptUsed: str = Field(..., min_length=1, max_length=2000)
    workspaceId: str | None = None


class ArtifactSummary(BaseModel):
    id: str
    name: str
    kind: str
    workspaceId: str


class ArtifactVersionSummary(BaseModel):
    id: str
    createdAt: str
    promptUsed: str


class ArtifactShareCreateResponse(BaseModel):
    shareId: str
    token: str
    shareUrl: str
    expiresAt: str


class ArtifactShareListItem(BaseModel):
    shareId: str
    shareUrl: str
    expiresAt: str
    revoked: bool
    expired: bool
    createdAt: str


class ArtifactSharedView(BaseModel):
    artifactId: str
    name: str
    kind: str
    html: str
    versionId: str


class WorkspaceCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)


class WorkspaceSummary(BaseModel):
    id: str
    name: str
    role: str


class WorkspaceMemberInviteRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    name: str = Field(..., min_length=1, max_length=120)
    role: str = Field(..., pattern="^(viewer|editor|admin)$")


class WorkspaceMemberRoleUpdateRequest(BaseModel):
    role: str = Field(..., pattern="^(viewer|editor|admin)$")


class WorkspaceMemberSummary(BaseModel):
    id: str
    email: str
    name: str
    role: str
    isOwner: bool = False
