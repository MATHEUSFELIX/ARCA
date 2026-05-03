# ARCA

ARCA (Artifact & Report Creation Atelier) is an AI-powered internal platform for:

- Generating live HTML dashboards from connector data.
- Generating HTML slide decks from visual templates and content outlines.

## Monorepo layout

- `apps/web`: Next.js 14 (App Router), TypeScript, Tailwind.
- `apps/api`: FastAPI, async services, provider router, connector abstraction.
- `infra`: local infrastructure via Docker Compose.

## Current phase

The project now includes:

- Production-ready API base (`/api/v1`) with PostgreSQL persistence.
- JWT-based dev authentication for protected endpoints.
- Provider router with retry/backoff/fallback chain.
- Multi-provider adapters (Anthropic/OpenAI/Gemini/Ollama Cloud) with graceful fallback.
- Dashboard/slides generation UI plus artifact save/list flow.
- Workspace-scoped collaboration (workspace membership + role checks).
- Version history endpoints with restore.
- Time-limited share links for public artifact viewing.
- Workspace realtime events via WebSocket feed.
- Audit trail endpoint with filters and pagination.

## Quick start

## Prerequisites

- Node.js 22+
- Python 3.13+ (3.14 ok: use `pydantic` 2.13+ — ver `apps/api/requirements.txt`).
- Docker Desktop

### 1) Start infrastructure

```bash
docker compose -f infra/docker-compose.yml up -d
```

### 2) Start API

```bash
cd apps/api
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

No **Windows**, use o entrypoint que ajusta o event loop do asyncio **antes** do Uvicorn (necessário para `psycopg` + SQLAlchemy async):

```bash
python run_server.py --port 8000
```

Noutros sistemas: `uvicorn main:app --reload --port 8000`

Optional: cria `apps/api/.env` (a repo inclui um exemplo mínimo com `DATABASE_URL` para o Postgres do Docker).

### 3) Start Web

```bash
npm install
npm run dev -w @arca/web
```

Web: `http://localhost:3000`  
API docs: `http://localhost:8000/docs`

## Preview público (testar fora do PC)

Não commitamos chaves de hospedagem; o caminho simples é **túnel HTTPS** (por exemplo [Cloudflare Quick Tunnels](https://developers.cloudflare.com/cloudflare-one/connections/connect-apps/do-more-with-tunnels/trycloudflare/)) apontando para a web em `3000`, com a API acessível de duas formas:

1. **Só a UI (REST, dashboards, compartilhado via link)**  
   - Suba: Docker (`infra/docker-compose`), API (ex.: `python run_server.py` no Windows ou `uvicorn` na porta que escolheres), web em produção local (`npm run build` + `npm run start -w @arca/web -- -p <porta>`).  
   - O front usa o mesmo host para `/api/...` e Next encaminha para a API: defina `INTERNAL_API_URL` **no `next build` e no `next start`** para bater certo com a API (ex.: `http://127.0.0.1:8000`).  
   - Rode um túnel (`localtunnel`, `cloudflared`, etc.) para a **mesma porta** da web e abra o `https` gerado. Na primeira visita, o `loca.lt` pode pedir um IP de confirmação.  
2. **Feed em tempo real (WebSocket)** em outro dispositivo: a conexão WS não passa por esse proxy; nesse caso rode um **segundo túnel** na porta `8000` e, em `apps/web/.env.local`, defina `NEXT_PUBLIC_API_BASE_URL` com a URL `https` desse túnel (e reinicie a web).

Script de lembrete (Windows): `.\scripts\preview-public.ps1`

## Authentication (dev flow)

For local development, use `Dev Login` in dashboard/slides pages:

1. Enter email/name and click `Entrar`.
2. App stores bearer token in browser localStorage.
3. Protected routes (`/api/v1/generate/*`, `/api/v1/artifacts`) use this token.

## Collaboration and RBAC

- Workspace context is provided via `X-Workspace-Id` header.
- Role model:
  - `viewer`: read artifacts and versions
  - `editor`: generate, create artifacts, restore versions, create share links
  - `admin`: all editor permissions + workspace member management
- New endpoints:
  - `GET/POST /api/v1/workspaces`
  - `GET/POST /api/v1/workspaces/members`
  - `GET /api/v1/artifacts/{artifactId}/versions`
  - `POST /api/v1/artifacts/{artifactId}/restore/{versionId}`
  - `POST /api/v1/artifacts/{artifactId}/share`
  - `GET /api/v1/shared/{token}` (public)
  - `GET /api/v1/audit-logs?action=&targetType=&page=&pageSize=`
  - `WS /api/v1/ws/workspaces/{workspaceId}?token=<jwt>`

## API tests (RBAC + Audit)

From `apps/api` (Python 3.13 recommended):

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
pytest
```

## E2E tests

From `apps/web`:

```bash
npm install
npx playwright install
npm run test:e2e
```
