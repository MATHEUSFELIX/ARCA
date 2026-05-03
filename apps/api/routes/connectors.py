from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from connectors.registry import CONNECTOR_REGISTRY
from db import get_db_session
from dependencies.workspace import require_min_role
from repositories.audit_repository import AuditRepository
from services.realtime import realtime_hub
from services.upload_dataset_store import upload_dataset_store

router = APIRouter()


@router.get("/connectors")
async def list_connectors() -> list[dict]:
    return [
        {"name": name, "schema": connector.schema()}
        for name, connector in CONNECTOR_REGISTRY.items()
    ]


@router.get("/connectors/uploads")
async def list_uploaded_datasets(membership=Depends(require_min_role({"viewer", "editor", "admin"}))):
    return upload_dataset_store.list_datasets(membership.workspace_id)


@router.post("/connectors/uploads")
async def upload_dataset(
    file: UploadFile = File(...),
    membership=Depends(require_min_role({"editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
):
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large. Max size: 20MB.")

    item = upload_dataset_store.add_dataset(
        workspace_id=membership.workspace_id,
        filename=file.filename or "dataset.bin",
        content_type=file.content_type,
        content=content,
    )

    audit_repo = AuditRepository(session)
    await audit_repo.log(
        workspace_id=membership.workspace_id,
        actor_user_id=membership.user_id,
        action="connector.upload.create",
        target_type="connector_upload",
        target_id=item["id"],
        details=f"fileName={item['fileName']};format={item['format']};sizeBytes={item['sizeBytes']}",
    )
    await realtime_hub.broadcast(
        membership.workspace_id,
        {
            "type": "connector.upload.create",
            "datasetId": item["id"],
            "fileName": item["fileName"],
            "format": item["format"],
            "actorUserId": membership.user_id,
        },
    )

    return item
