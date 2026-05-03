from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from connectors.registry import get_connector
from db import get_db_session
from dependencies.workspace import require_min_role
from repositories.audit_repository import AuditRepository
from models.schemas import (
    GenerateDashboardRequest,
    GenerateSlidesRequest,
    GenerationResponse,
)
from services.model_router import ModelRouter
from services.realtime import realtime_hub

router = APIRouter()
model_router = ModelRouter()


@router.post("/generate/dashboard", response_model=GenerationResponse)
async def generate_dashboard(
    payload: GenerateDashboardRequest,
    membership=Depends(require_min_role({"editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> GenerationResponse:
    if not payload.connectors:
        raise HTTPException(status_code=400, detail="At least one connector is required.")

    connector_data: dict[str, dict] = {}
    for connector_name in payload.connectors:
        try:
            connector = get_connector(connector_name)
        except KeyError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        params = {
            "workspace_id": membership.workspace_id,
            **payload.connectorParams.get(connector_name, {}),
        }
        connector_data[connector_name] = await connector.fetch(params)

    result, fallback_used = await model_router.generate_dashboard(
        prompt=payload.prompt,
        context={"connectors": connector_data},
    )
    audit_repo = AuditRepository(session)
    await audit_repo.log(
        workspace_id=membership.workspace_id,
        actor_user_id=membership.user_id,
        action="generation.dashboard",
        target_type="generation",
        target_id="dashboard",
        details=f"connectors={','.join(payload.connectors)};fallback={fallback_used}",
    )
    await realtime_hub.broadcast(
        membership.workspace_id,
        {
            "type": "generation.dashboard",
            "connectors": payload.connectors,
            "fallbackUsed": fallback_used,
            "actorUserId": membership.user_id,
        },
    )
    return GenerationResponse(html=result.html, model=result.model, fallbackUsed=fallback_used)


@router.post("/generate/slides", response_model=GenerationResponse)
async def generate_slides(
    payload: GenerateSlidesRequest,
    membership=Depends(require_min_role({"editor", "admin"})),
    session: AsyncSession = Depends(get_db_session),
) -> GenerationResponse:
    result, fallback_used = await model_router.generate_slides(
        outline=payload.outline,
        design_system=payload.designSystem,
    )
    audit_repo = AuditRepository(session)
    await audit_repo.log(
        workspace_id=membership.workspace_id,
        actor_user_id=membership.user_id,
        action="generation.slides",
        target_type="generation",
        target_id="slides",
        details=f"fallback={fallback_used}",
    )
    await realtime_hub.broadcast(
        membership.workspace_id,
        {
            "type": "generation.slides",
            "fallbackUsed": fallback_used,
            "actorUserId": membership.user_id,
        },
    )
    return GenerationResponse(html=result.html, model=result.model, fallbackUsed=fallback_used)
