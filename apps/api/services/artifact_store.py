from uuid import uuid4

from models.schemas import ArtifactCreateRequest, ArtifactSummary

# In-memory store for MVP scaffold.
_ARTIFACTS: dict[str, ArtifactCreateRequest] = {}


def create_artifact(payload: ArtifactCreateRequest) -> ArtifactSummary:
    artifact_id = str(uuid4())
    _ARTIFACTS[artifact_id] = payload
    return ArtifactSummary(id=artifact_id, name=payload.name, kind=payload.kind)


def list_artifacts() -> list[ArtifactSummary]:
    result: list[ArtifactSummary] = []
    for artifact_id, payload in _ARTIFACTS.items():
        result.append(ArtifactSummary(id=artifact_id, name=payload.name, kind=payload.kind))
    return result
