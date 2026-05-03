# ARCA — Artifact & Report Creation Atelier
### Project Plan · v1.1 · May 2026

> AI-powered platform for generating interactive dashboards and professional HTML presentations — from template to output in seconds.

---

## Table of Contents

1. [Overview](#1-overview)
2. [Requirements](#2-requirements)
3. [Design](#3-design)
4. [Technology](#4-technology)
5. [Tasks & Roadmap](#5-tasks--roadmap)
6. [Security & Compliance](#6-security--compliance)
7. [Cost & Capacity Baseline](#7-cost--capacity-baseline)

---

## 1. Overview

### What is ARCA?

ARCA is an internal AI Artifact Studio with two core modules:

- **Live Dashboards** — Generate interactive HTML dashboards connected to real data sources (Databricks, SQL, APIs) using natural language prompts
- **Slide Presentations** — Upload a PDF or image template, extract its design system via Claude Vision, and generate a complete HTML presentation faithful to that visual identity

### Target Users

| Profile | Use Case |
|---|---|
| Data Analysts | Generate recurring dashboards from Databricks queries |
| Strategy Teams | Create client presentations from internal templates |
| Product Managers | Build KPI dashboards without engineering support |
| Consultants | Deliver branded presentations (Mastercard, Santander, Inter, C6) |

### Success Metrics

- Dashboard generation time < 30 seconds
- Template analysis accuracy ≥ 90% design fidelity
- Artifact load time < 2 seconds (with Redis cache)
- Zero API key exposure in frontend

---

## 2. Requirements

### 2.1 Functional Requirements

#### Module A — Live Dashboards

| ID | Requirement | Priority |
|---|---|---|
| DA-01 | User can describe a dashboard via natural language prompt | Must Have |
| DA-02 | User can select one or more data connectors before generation | Must Have |
| DA-03 | System generates a self-contained HTML dashboard with Chart.js | Must Have |
| DA-04 | Dashboard renders inside a sandboxed iframe | Must Have |
| DA-05 | User can rename and save the dashboard to a personal library | Must Have |
| DA-06 | Saved dashboard can be refreshed to pull new connector data | Must Have |
| DA-07 | User can export the dashboard as a standalone `.html` file | Must Have |
| DA-08 | Dashboard library supports search and filter by connector/tag | Should Have |
| DA-09 | Each save creates a new version (linear history; metadata + snapshot refs) | Should Have (MVP: list + restore; **advanced diff UI** post-MVP) |
| DA-10 | User can restore a previous version | Should Have |
| DA-11 | Dashboard can be shared via time-limited link (24h token) | Post-MVP (v1.1+; JWT share system) |

#### Module B — Slide Presentations

| ID | Requirement | Priority |
|---|---|---|
| SL-01 | User can upload up to 4 template files (JPG, PNG, PDF) | Must Have |
| SL-02 | System extracts design system JSON from templates via Claude Vision | Must Have |
| SL-03 | Extracted design system is previewed (palette, typography, layout flags) | Must Have |
| SL-04 | User can input presentation content as free-form text outline | Must Have |
| SL-05 | System generates a complete multi-slide HTML presentation | Must Have |
| SL-06 | Player supports keyboard navigation (← →) and progress dots | Must Have |
| SL-07 | User can export presentation as standalone `.html` | Must Have |
| SL-08 | Design systems are saved as reusable templates in a library | Should Have |
| SL-09 | User can export presentation as PDF (slide-by-slide, 16:9) | Post-MVP (v1.1+; worker queue per §7.4) |
| SL-10 | Presenter Mode: current slide + next slide preview + timer | Post-MVP (v1.1+) |
| SL-11 | In-slide element editor (click to edit text inline) | Could Have |
| SL-12 | Auto-translation of presentation to another language | Could Have |

#### Platform (shared)

| ID | Requirement | Priority |
|---|---|---|
| PL-01 | User authentication via SSO / OAuth | Must Have |
| PL-02 | Unified artifact library across both modules | Must Have |
| PL-03 | Workspace support: team-scoped artifact access | Post-MVP (v1.1+; MVP is personal library + SSO) |
| PL-04 | Role-based permissions: viewer / editor / admin | Post-MVP (v1.1+; aligns with workspace rollout) |
| PL-05 | Full audit trail: who generated, when, which prompt (pseudonymized post-deletion per §6.4) | Must Have |
| PL-06 | Notifications when a shared artifact is updated | Post-MVP (v1.1+; real-time delivery not in MVP scope) |
| PL-07 | All backend routes are versioned from day one (`/api/v1/...`) | Must Have |
| PL-08 | AI provider abstraction layer supports Anthropic, OpenAI, Gemini and Ollama Cloud | Must Have |
| PL-09 | Model router supports retry + fallback chain per task type | Must Have |
| PL-10 | Model/version governance is pinned per release with controlled update windows | Should Have |

---

### 2.2 Non-Functional Requirements

| Category | Requirement |
|---|---|
| **Performance** | Dashboard generation streaming starts within 3s of submission |
| **Performance** | Redis connector cache TTL: 5 minutes per connector per user |
| **Scalability** | API supports 50 concurrent generation requests |
| **Reliability** | 99.5% uptime SLA for the generation endpoint |
| **Reliability** | Generation retries with exponential backoff and graceful fallback on provider errors |
| **Reliability** | Circuit breaker per AI provider (open after sustained failures; half-open probes before full restore) |
| **Security** | AI provider API keys never exposed in client-side code |
| **Security** | All generated HTML sanitized before storage |
| **Security** | Iframes use `sandbox="allow-scripts"` — no DOM parent access |
| **Compliance** | Connector data used only in-memory during generation — never persisted |
| **Observability** | Per-connector latency; token usage and cost per model; p95 generation latency; generation and connector failure rates tracked |
| **UX** | Generation failures return provider-agnostic, actionable messages (no raw stack traces or secret leakage to clients) |
| **Accessibility** | Keyboard-navigable UI, WCAG 2.1 AA contrast on all surfaces |
| **Portability** | Exported HTML files are fully self-contained (no external CDN deps) |

---

### 2.3 Connector Requirements

Each connector must implement the `BaseConnector` interface:

```
BaseConnector
  ├── fetch(params) → { source, data, fetchedAt }
  ├── validate(params) → boolean
  └── schema() → JSONSchema   # for UI form generation
```

**Connectors in scope for MVP (v1):** ship only what reduces schedule risk for one developer.

| Connector | Data Type | Auth Method |
|---|---|---|
| Databricks | SQL query results, Delta Lake tables | Personal Access Token |
| Generic REST | Any JSON endpoint | Bearer / API key |

**Connectors planned post-MVP (v1.1+):** add after dashboard + slides base, library, and HTML export are stable.

| Connector | Data Type | Auth Method |
|---|---|---|
| PostgreSQL / Spark SQL | Generic SQL queries | Connection string |
| PicPay Internal API | Transaction, auth, user metrics | Internal API key |
| Slack | Channel messages, thread summaries | OAuth Bot Token |
| Google Sheets | Spreadsheet ranges | OAuth |
| Jira | Issues, sprints, velocity | API token |
| Google Calendar | Events, availability | OAuth |

---

## 3. Design

### 3.1 Brand Identity

**Name:** ARCA — *Artifact & Report Creation Atelier*

> In Latin, *arca* means strongbox or treasury — a place that safeguards what matters. In Portuguese, it echoes *Arca da Aliança* (Ark of the Covenant): something that contains the essential. Short, memorable, language-agnostic.

**Logo concept:** Two overlapping circles, directly inspired by the Mastercard mark. The left circle (red) represents the Dashboards module — data, analysis, intelligence. The right circle (orange) represents Slides — communication, narrative, impact. The overlap is the AI layer that bridges both.

**Tagline:** *Generate. Present. Decide.*

---

### 3.2 Color Palette

| Token | Hex | Usage |
|---|---|---|
| `--mc-red` | `#EB001B` | Primary CTAs, alerts, dashboard accents |
| `--mc-orange` | `#F79E1B` | Slides module, highlights, progress states |
| `--mc-overlap` | `#FF5F00` | Hover states, gradients, AI-related elements |
| `--mc-dark` | `#1A1A2A` | Header background, body text, premium surfaces |
| `--bg` | `#FAF9F7` | Global light background |
| `--surface` | `#FFFFFF` | Cards, panels, modals |
| `--gray-50` | `#F7F6F4` | Subtle backgrounds, code blocks |
| `--gray-100` | `#EEECE9` | Borders, dividers |
| `--gray-500` | `#857E74` | Secondary text, labels |
| `--gray-700` | `#4A4540` | Body text |

---

### 3.3 Typography

| Role | Font | Weight | Usage |
|---|---|---|---|
| Display | Syne | 800–900 | Page titles, logo, large numerals |
| UI / Body | DM Sans | 400–700 | All interface text, buttons, labels |
| Code / Data | DM Mono | 400–500 | SQL queries, hex values, code blocks |

All fonts loaded via Google Fonts CDN. Fallback stack: `system-ui, sans-serif`.

---

### 3.4 Layout & Navigation

```
┌─────────────────────────────────────────────────────┐
│  HEADER  [ ARCA logo ]  [ module tabs ]  [ user ]   │
├──────────┬──────────────────────────────────────────┤
│          │                                          │
│ SIDEBAR  │         MAIN CONTENT AREA               │
│          │                                          │
│ Library  │  Home Menu / Dashboard Builder /        │
│ Recent   │  Slide Builder / Player / Library        │
│ Tags     │                                          │
│          │                                          │
└──────────┴──────────────────────────────────────────┘
```

**Navigation states:**

- `/` → Home Menu (module selector)
- `/dashboards` → Dashboard builder + library
- `/dashboards/:id` → Dashboard viewer (iframe + toolbar)
- `/slides` → Slide builder + library
- `/slides/:id` → Presentation player

---

### 3.5 Key UI Flows

#### Flow A — Generate Dashboard

```
Select connectors → Write prompt → Submit
  → Backend fetches connector data
  → ModelRouter streams HTML from the selected provider
  → iframe renders result
  → User names + saves
  → Version created in DB
```

#### Flow B — Generate Slides

```
Upload template files (JPG/PNG/PDF)
  → Vision-capable model (via ModelRouter) analyzes design
  → Design system JSON extracted
  → User reviews palette + typography preview
  → User writes content outline
  → ModelRouter generates HTML presentation (primary + fallback chain)
  → Player renders with navigation bridge
  → User exports standalone HTML (MVP); PDF export deferred to post-MVP worker (§7.4)
```

---

### 3.6 Component Library

| Component | Description |
|---|---|
| `<ArcaLogo />` | SVG logo with two overlapping circles, scalable |
| `<ConnectorChip />` | Selectable tag with connector icon and color |
| `<ArtifactCard />` | Library card with preview thumbnail, name, date, tags |
| `<IframeViewer />` | Sandboxed iframe wrapper with toolbar and refresh |
| `<SlidePlayer />` | Presentation player with dot navigation and keyboard support |
| `<DesignSystemPreview />` | Color swatches + typography preview from extracted JSON |
| `<VersionHistory />` | Timeline of artifact versions with diff viewer |
| `<PromptBox />` | Textarea with connector context and character count |
| `<StreamingIndicator />` | Animated generation progress with SSE status |

---

## 4. Technology

### 4.1 Frontend

| Technology | Version | Purpose |
|---|---|---|
| Next.js | 14 (App Router) | Main framework, SSR, routing |
| TypeScript | 5.x | Type safety across the codebase |
| Tailwind CSS | 3.x | Utility-first styling with ARCA design tokens |
| Syne + DM Sans | Google Fonts | Brand typography |
| `@anthropic-ai/sdk` | latest | Anthropic client when web app calls server routes (no keys in browser) |
| `eventsource-parser` | latest | SSE streaming for generation progress |
| `next-auth` | 4.x | Authentication + session management |
| `swr` | 2.x | Data fetching, cache, revalidation |
| PDF export | — | UI enqueues export only; **no** Chromium/Puppeteer on Vercel edge or serverless — execution exclusively on backend worker (see §7.4) |

### 4.2 Backend

| Technology | Version | Purpose |
|---|---|---|
| FastAPI | 0.111+ | REST API, async, OpenAPI auto-docs |
| Python | 3.12 | Runtime |
| SQLAlchemy | 2.x | ORM with async support |
| Alembic | 1.x | Database migrations |
| Celery | 5.x | Async task queue (PDF export, notifications) |
| `anthropic` / `openai` / `google-genai` / HTTP to Ollama Cloud | per provider | Model adapters behind `ModelProvider`; keys only in worker env |
| `pdf2image` + Pillow | latest | PDF → image conversion for Vision analysis |
| `boto3` | latest | S3 / MinIO artifact storage |
| `redis-py` | 5.x | Cache client |
| `httpx` | 0.27+ | Async HTTP client for connector REST calls |

### 4.3 Data & Storage

| Technology | Role | Notes |
|---|---|---|
| PostgreSQL 16 | Primary database | Artifacts metadata, users, versions, audit log |
| Redis 7 | Connector cache + rate limiting | TTL 5min per connector response |
| S3 / MinIO | HTML artifact storage | One object per version, ~50–500KB average |
| Databricks | Primary data connector | Unity Catalog + SQL Warehouse API |

### 4.4 Infrastructure

| Technology | Role |
|---|---|
| Docker + Docker Compose | Local development (Postgres, Redis, MinIO, API) |
| GitHub Actions | CI: lint, typecheck, unit tests, E2E on PR |
| Vercel | Frontend deploy (Next.js, edge functions) |
| Railway / Render | Backend deploy (FastAPI + Celery worker) |
| Cloudflare | CDN, WAF, DDoS protection |

### 4.5 Testing

| Layer | Tool | Coverage Target |
|---|---|---|
| Unit — connectors | pytest + httpx mock | 90% |
| Unit — generation prompts | pytest + response fixtures | 80% |
| Integration — API routes | pytest + TestClient | 85% |
| E2E — dashboard flow | Playwright | Full happy path |
| E2E — slides flow | Playwright | Full happy path |
| Visual regression | Playwright screenshots | Key UI states |

### 4.6 Project Structure (Monorepo)

```
arca/
├── apps/
│   ├── web/                        # Next.js 14
│   │   ├── app/
│   │   │   ├── (auth)/             # Login, SSO callback
│   │   │   ├── (app)/
│   │   │   │   ├── page.tsx        # Home menu
│   │   │   │   ├── dashboards/     # Dashboard module
│   │   │   │   └── slides/         # Slides module
│   │   │   └── api/                # Next.js API routes (proxy)
│   │   ├── components/
│   │   │   ├── brand/              # ArcaLogo, palette tokens
│   │   │   ├── dashboard/          # ConnectorChip, PromptBox, IframeViewer
│   │   │   ├── slides/             # UploadZone, DesignPreview, SlidePlayer
│   │   │   └── shared/             # ArtifactCard, VersionHistory, Btn
│   │   └── lib/
│   │       ├── api.ts              # Typed API client
│   │       ├── hooks/              # useArtifact, useGenerate, useStream
│   │       └── utils/              # base64, html-sanitize, export
│   │
│   └── api/                        # FastAPI
│       ├── main.py
│       ├── routes/
│       │   ├── generate.py         # POST /api/v1/generate/dashboard, /api/v1/generate/slides
│       │   ├── artifacts.py        # CRUD + versions
│       │   ├── connectors.py       # List + test connectors
│       │   └── auth.py             # Validate NextAuth session tokens
│       ├── connectors/
│       │   ├── base.py             # BaseConnector ABC
│       │   ├── databricks.py
│       │   ├── sql.py
│       │   ├── slack.py
│       │   ├── sheets.py
│       │   └── rest.py
│       ├── services/
│       │   ├── model_router.py     # Multi-provider routing + fallback policies
│       │   ├── providers/          # Anthropic, OpenAI, Gemini, Ollama adapters
│       │   ├── storage.py          # S3 upload/download
│       │   ├── cache.py            # Redis connector cache
│       │   └── pdf_export.py       # Chromium headless export (worker only; §7.4)
│       └── models/
│           ├── artifact.py
│           ├── version.py
│           └── user.py
│
├── packages/
│   ├── ui/                         # Shared React components (future)
│   ├── types/                      # Shared TypeScript interfaces
│   └── config/
│       ├── tailwind.config.js      # ARCA design tokens
│       └── eslint.config.js
│
├── infra/
│   ├── docker-compose.yml
│   └── k8s/                        # Production manifests
│
└── docs/
    ├── adr/                        # Architecture Decision Records
    └── openapi.yaml                # API spec (auto-generated)
```

---

### 4.7 AI Provider Layer (Multi-Model)

ARCA uses a provider abstraction to avoid lock-in and to improve resilience/cost control.

| Component | Responsibility |
|---|---|
| `ModelProvider` | Unified interface for Anthropic, OpenAI, Gemini and Ollama Cloud |
| `ModelRouter` | Chooses model by task class (`dashboard`, `slides`, `vision`, `refinement`) |
| `FallbackPolicy` | Ordered failover chain per task with retry/backoff |
| `ModelRegistry` | Pins approved model versions per release and tracks deprecations |
| `UsageTracker` | Captures token usage, latency and cost per request/provider/model |

**Default routing policy (v1.1):**

- **Dashboard generation:** cost-efficient text/code models
- **Slides generation:** high-fidelity layout/text models
- **Template vision analysis:** multimodal vision-capable models
- **Fallback:** automatic fallback across providers when timeout/429/5xx occurs

**Version governance:**

- Production uses pinned model IDs per release
- Model upgrades happen in scheduled windows with regression checks
- Breaking model behavior is rollbackable via router config (no code redeploy)

**Fallback matrix by task class (policy defaults; exact model IDs live in `ModelRegistry`):**

| Task class | Primary intent | Failover behavior |
|---|---|---|
| `dashboard` | Cost-efficient text/code generation | Retry with backoff → second provider in chain → user-facing degraded message if exhausted |
| `slides` | High-fidelity layout and copy | Same as dashboard; prefer models with strong long-context layout |
| `vision` | Template / PDF frame analysis | Time-bounded retries; fall back to alternate multimodal provider before failing the job |
| `refinement` | Small follow-up edits / patches | Short chain; fast timeout; optional single-provider mode |

---

## 5. Tasks & Roadmap

### 5.0 MVP vs Post-MVP scope

**MVP (end of Phase 4, ~8 weeks, one full-stack developer):** Databricks + Generic REST connectors; live dashboards with Chart.js; slide pipeline with design-system extraction and base player; unified artifact library; standalone **HTML** export for dashboards and slides; authentication; `sandbox="allow-scripts"` default viewer; sanitization; audit trail compatible with LGPD pseudonymization; multi-provider **ModelProvider** + **ModelRouter** with fallback; API versioned under `/api/v1/...`; observability and rate limits as in Phase 4.

**Explicitly post-MVP (v1.1 / v1.2):** workspaces and RBAC beyond personal scope; real-time or in-app notifications (PL-06); advanced version **diff** UI; share links with JWT; Presenter Mode extras; **PDF** export in production worker; extended connector pack (Slack, Sheets, Jira, Calendar, extra SQL); collaboration-focused hardening.

### 5.1 Phase Overview

```
Week  1  2  3  4  5  6  7  8  9 10 11 12
      ├──────┤
Ph 1  ██████                               Foundation & Identity (MVP)
            ├──────┤
Ph 2        ██████                         Dashboard MVP
                   ├──────┤
Ph 3              ██████                   Slides MVP
                         ├──────┤
Ph 4                    ██████             Hardening + Go-Live MVP
                               ├──────────┤
Ph 5                          ████████████ Post-MVP Collaboration & Advanced Features
```

---

### 5.2 Phase 1 — Foundation & Identity (Weeks 1–2)

**Goal:** Establish infrastructure, design system, and authentication.

| # | Task | Days | Owner |
|---|---|---|---|
| 1.1 | Initialize monorepo (pnpm workspaces + Turborepo) | 0.5 | Dev |
| 1.2 | Scaffold Next.js 14 app with TypeScript + ESLint + Prettier | 0.5 | Dev |
| 1.3 | Configure Tailwind with ARCA design tokens (colors, fonts, radius) | 1 | Dev |
| 1.4 | Implement base component library (Btn, Card, Tag, Input, Spinner) | 2 | Dev |
| 1.5 | Build ArcaLogo SVG component (scalable, all size variants) | 0.5 | Dev |
| 1.6 | Scaffold FastAPI with health check, CORS, OpenAPI | 0.5 | Dev |
| 1.7 | Docker Compose: PostgreSQL 16 + Redis 7 + MinIO | 0.5 | Dev |
| 1.8 | SQLAlchemy models: User, Artifact, ArtifactVersion, AuditLog | 1 | Dev |
| 1.9 | Alembic initial migration | 0.5 | Dev |
| 1.10 | Implement NextAuth with SSO / OAuth provider | 1 | Dev |
| 1.11 | Auth middleware (protected routes + API session validation) | 0.5 | Dev |
| 1.12 | App shell layout: header + sidebar + content area | 1 | Dev |
| 1.13 | Home menu page (two module cards with library counts) | 1 | Dev |
| 1.14 | GitHub Actions: lint + typecheck + unit test pipeline | 0.5 | Dev |
| 1.15 | Deploy staging environment | 0.5 | Dev |

**Total: ~11 days across 2 weeks**

---

### 5.3 Phase 2 — Dashboard MVP (Weeks 3–4)

**Goal:** First end-to-end dashboard flow for production MVP.

| # | Task | Days | Owner |
|---|---|---|---|
| 2.1 | Define `BaseConnector` ABC + connector registry pattern | 1 | Dev |
| 2.2 | Implement DatabricksConnector (SQL Warehouse API + token auth) | 2 | Dev |
| 2.3 | Implement RESTConnector (generic JSON endpoint, bearer / API key) | 1 | Dev |
| 2.4 | Redis cache layer for connector responses (TTL 5min) | 0.5 | Dev |
| 2.5 | `POST /api/v1/generate/dashboard` endpoint with streaming | 1.5 | Dev |
| 2.6 | ModelRouter v1: primary + fallback model for dashboard generation | 1 | Dev |
| 2.7 | SSE streaming response to frontend (Server-Sent Events) | 1 | Dev |
| 2.8 | Frontend: ConnectorChip selector + PromptBox + guardrails (max 2000 chars) | 1 | Dev |
| 2.9 | Frontend: StreamingIndicator with real-time generation feedback | 0.5 | Dev |
| 2.10 | IframeViewer component with `sandbox="allow-scripts"` + refresh/export | 1 | Dev |
| 2.11 | `POST /api/v1/artifacts` + version storage in S3 | 1 | Dev |
| 2.12 | Dashboard library page with search/filter by connector | 1 | Dev |
| 2.13 | Export as standalone `.html` (inline critical assets) | 0.5 | Dev |

**Total: ~12 days across 2 weeks**

---

### 5.4 Phase 3 — Slides MVP (Weeks 5–6)

**Goal:** First end-to-end slides flow with template-based generation.

| # | Task | Days | Owner |
|---|---|---|---|
| 3.1 | File upload endpoint (multipart, max 4 files, 20MB limit) | 0.5 | Dev |
| 3.2 | PDF → image conversion service (pdf2image + Pillow, 150dpi) | 1 | Dev |
| 3.3 | Frontend: UploadZone with drag-and-drop + file type validation | 1 | Dev |
| 3.4 | `POST /api/v1/generate/design-system` — vision analysis endpoint | 1 | Dev |
| 3.5 | Design system JSON schema definition and validation (Pydantic) | 0.5 | Dev |
| 3.6 | Frontend: DesignSystemPreview (palette swatches, typography, layout flags) | 1 | Dev |
| 3.7 | Slides generation prompt engineering (design fidelity + slide archetypes) | 1.5 | Dev |
| 3.8 | `POST /api/v1/generate/slides` endpoint with ModelRouter fallback | 1 | Dev |
| 3.9 | SlidePlayer component with keyboard navigation + progress dots | 1 | Dev |
| 3.10 | Slides library page + template reuse (basic) | 1 | Dev |
| 3.11 | Export as standalone `.html` | 0.5 | Dev |

**Total: ~10 days across 2 weeks**

---

### 5.5 Phase 4 — Hardening & MVP Go-Live (Weeks 7–8)

**Goal:** Stabilize MVP, enforce security/compliance baselines and deploy safely.

| # | Task | Days | Owner |
|---|---|---|---|
| 4.1 | Retry/backoff + provider fallback policies for generation endpoints | 1 | Dev |
| 4.2 | Rate limiting middleware: per-user and per-workspace | 0.5 | Dev |
| 4.3 | HTML sanitization + script injection scanning before storage | 0.5 | Dev |
| 4.4 | CSP audit + iframe sandbox audit (`allow-scripts` only in untrusted mode) | 0.5 | Dev |
| 4.5 | Sentry integration (frontend + backend) | 0.5 | Dev |
| 4.6 | OpenTelemetry metrics: p95 generation, provider errors, token/cost tracking | 1 | Dev |
| 4.7 | Playwright E2E: dashboard + slides happy path | 1.5 | Dev |
| 4.8 | pytest unit/integration: connectors + API routes | 1 | Dev |
| 4.9 | Production deploy: Vercel (web) + Railway/Render (API + worker) | 0.5 | Dev |
| 4.10 | Smoke tests + rollback runbook + onboarding docs | 1 | Dev |

**Total: ~8 days across 2 weeks**

---

### 5.6 Phase 5 — Post-MVP Collaboration & Advanced Features (Weeks 9–12)

**Goal:** Expand into team collaboration and advanced delivery capabilities.

| # | Task | Days | Owner |
|---|---|---|---|
| 5.1 | Version history UI with timeline + restore previous version | 2 | Dev |
| 5.2 | Share token system: JWT 24h + revocation | 1 | Dev |
| 5.3 | Workspace model + role-based permissions | 2 | Dev |
| 5.4 | In-app notifications (WebSocket) | 1.5 | Dev |
| 5.5 | Presenter Mode (next slide + notes + timer) | 1.5 | Dev |
| 5.6 | PDF export pipeline in backend worker (Chromium) | 1.5 | Dev |
| 5.7 | Extended connectors (Slack, Sheets, Jira, Calendar, SQL advanced) | 3 | Dev |
| 5.8 | Advanced visual regression + performance budget automation | 1 | Dev |

**Total: ~13.5 days across 4 weeks**

---

### 5.7 Total Summary

| Phase | Weeks | Est. Days |
|---|---|---|
| 1 — Foundation | 1–2 | 11 |
| 2 — Dashboard MVP | 3–4 | 12 |
| 3 — Slides MVP | 5–6 | 10 |
| 4 — Hardening & Go-Live | 7–8 | 8 |
| 5 — Post-MVP Features | 9–12 | 13.5 |
| **Total** | **12 weeks** | **~54.5 days** |

> MVP target is the end of Week 8 for 1 full-stack developer. Weeks 9–12 are dedicated to collaboration and advanced capabilities.

---

## 6. Security & Compliance

### 6.1 API & Key Management

- AI provider API keys stored as server-side environment variables — never sent to the browser
- All model inference proxied through the FastAPI backend (`ModelRouter` / `ModelProvider` adapters)
- Connector credentials (tokens, connection strings) stored encrypted in PostgreSQL (using `pgcrypto` or Vault)
- NextAuth JWT tokens validated on every API request

### 6.2 Content Security

- All generated HTML sanitized with a server-side DOMPurify-equivalent before storage
- Default runtime for generated artifacts uses `sandbox="allow-scripts"` (no same-origin privileges)
- `allow-same-origin` is only permitted for trusted internal templates in explicitly flagged routes
- `Content-Security-Policy` header on Next.js blocks unauthorized external resources
- Generated artifacts scanned for script injection patterns before saving

### 6.3 Access Control

- All routes protected by NextAuth middleware (redirect to login if unauthenticated)
- Workspace-level RBAC: viewer (read-only), editor (create/edit), admin (manage members)
- Share links use short-lived JWT tokens (24h TTL, revocable by creator)
- Audit log captures: user ID, action type, artifact ID, timestamp, IP address

### 6.4 Data Handling

- Connector data (Databricks results, REST payloads, etc.) used only in-memory during generation — never written to database
- User prompts stored in `ArtifactVersion.prompt_used` field (encrypted at rest)

**LGPD-compatible retention (aligned with audit trail):** three classes of data are handled differently so legal erasure and security accountability do not conflict.

| Class | Examples | On user / workspace deletion request |
|---|---|---|
| **Personal / content** | Name, email, free-text prompts, uploaded templates, generated HTML bodies | Deleted or irreversibly anonymized per product policy; no indefinite retention of user content for marketing |
| **Operational metadata** | Artifact IDs, connector types used (not row-level payload), generation timestamps, model IDs | May be retained in shortened form for product analytics; identifiers pseudonymized where tied to a person |
| **Security & abuse evidence** | Auth events, rate-limit violations, IP + user agent for security incidents | Retained in **pseudonymized** form for a defined security window; then purged or further aggregated so individuals are not reasonably identifiable |

- Audit log rows map to the third class: after deletion, user IDs become stable pseudonyms; action types and artifact IDs remain for incident response
- Audit retention policy: minimum security retention window with automatic purge or deeper anonymization after the policy deadline
- No third-party analytics or ad tracking in the application

### 6.5 Rate Limiting

| Scope | Limit |
|---|---|
| Dashboard generation | 10 per user per hour |
| Slides generation | 10 per user per hour |
| Template analysis (Vision) | 20 per user per hour |
| PDF export | 5 per user per hour |
| Workspace (aggregate) | 100 generations per day |

---

## 7. Cost & Capacity Baseline

### 7.1 Assumptions

- Average generation cost (dashboard/slides combined): **USD 0.01–0.05** per artifact
- Workspace default limit: **100 generations/day**
- Monthly operating window considered: **30 days**

### 7.2 Baseline Estimate

| Scenario | Generations / month | Estimated AI Cost / month |
|---|---|---|
| Conservative | 1,000 | USD 10–50 |
| Expected | 3,000 | USD 30–150 |
| High usage | 10,000 | USD 100–500 |

### 7.3 Capacity Guardrails

- Provider-level rate limits and quotas configured in router policy
- Cost alerts by workspace and by provider/model
- Hard-stop thresholds for anomaly protection (burst and daily cap)
- Fallback to lower-cost models for non-critical generations when budget pressure is detected

### 7.4 Runtime Constraints (PDF / Chromium)

- PDF export runs **only** in a backend **Celery worker** on long-lived compute (Railway / Render or equivalent), never on Vercel Edge, never in Next.js serverless functions, and never in the browser for batch capture
- Frontend remains on Vercel for UI delivery and API proxying; the web app **enqueues** export jobs and polls or subscribes for completion
- **Queue:** Celery (or equivalent) with a dedicated `pdf_export` queue name; concurrency limited per worker to avoid OOM
- **Timeout:** hard cap per job (e.g. 5–10 minutes configurable); hung jobs marked failed and resources released
- **Retry:** at most N attempts (e.g. 2) with backoff for transient Chromium/network failures; non-retryable errors fail fast with a clear code
- **Error policy:** structured failure payload to the client (timeout, render error, unsupported slide count); dead-letter or logged context for ops without storing PII from connector payloads