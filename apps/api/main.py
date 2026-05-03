from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from db import engine
from models.db_models import Base
from routes.auth import router as auth_router
from routes.audit import router as audit_router
from routes.generate import router as generate_router
from routes.artifacts import router as artifacts_router
from routes.connectors import router as connectors_router
from routes.realtime import router as realtime_router
from routes.workspaces import router as workspaces_router

app = FastAPI(
    title="ARCA API",
    version="1.3.0",
    description="Artifact & Report Creation Atelier API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": "1.3.0"}


@app.on_event("startup")
async def on_startup() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


app.include_router(auth_router, prefix="/api/v1", tags=["auth"])
app.include_router(workspaces_router, prefix="/api/v1", tags=["workspaces"])
app.include_router(audit_router, prefix="/api/v1", tags=["audit"])
app.include_router(generate_router, prefix="/api/v1", tags=["generate"])
app.include_router(artifacts_router, prefix="/api/v1", tags=["artifacts"])
app.include_router(connectors_router, prefix="/api/v1", tags=["connectors"])
app.include_router(realtime_router, prefix="/api/v1", tags=["realtime"])
