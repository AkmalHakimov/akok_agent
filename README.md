# AI Coder Platform

Production-grade educational implementation of a modular AI coding system with isolated per-project preview runtimes.

## Stack

- Backend: FastAPI + modular multi-stage agent pipeline
- Frontend: Next.js 14 (App Router) + TypeScript + Tailwind CSS
- Orchestration: n8n workflow in Docker
- Persistence: file-based projects with `meta.json`
- Preview Runtime: Docker containers per generated project using reusable `preview-runner` image

## Repository Layout

```text
backend/
  main.py
  models.py
  config.py
  requirements.txt
  agent/
    intent.py
    planner.py
    generator.py
    memory.py
    llm_wrapper.py
    controller.py
  preview/
    manager.py
  storage/
    projects.py
frontend/
  app/
    layout.tsx
    page.tsx
    globals.css
  components/
    PromptForm.tsx
    ProjectStatus.tsx
    FileTree.tsx
    CodeViewer.tsx
  lib/
    api.ts
preview-runner/
  Dockerfile
  entrypoint.sh
n8n/
  workflow.json
docker-compose.yml
projects/
README.md
```

## End-to-End Flow

```text
Prompt submit
  -> n8n webhook
  -> /projects
  -> /agent/intent
  -> /agent/plan
  -> /agent/generate
  -> /agent/preview/start
  -> project files + preview metadata persisted to disk
  -> frontend polls project + preview status
  -> iframe renders preview URL
```

## Backend Architecture

### Agent pipeline

- `IntentAgent`: converts raw prompt into `IntentData`
- `PlannerAgent`: creates file plan (`FilePlanItem[]`)
- `GeneratorAgent`: produces multi-file output
- `MemoryModule`: central metadata and lifecycle state writes
- `AgentController`: orchestrates stage sequencing

### Preview runtime subsystem

- `PreviewManager` (`backend/preview/manager.py`) handles:
  - project-isolated container naming (`ai-coder-preview-proj_<id>`)
  - dynamic host port allocation (`4000-4999` by default)
  - container startup from reusable image (`ai-coder-preview-runner:latest`)
  - bind mounting `projects/proj_<id>` into `/workspace`
  - start/stop/status lifecycle operations
  - metadata sync to `meta.json`
  - idle cleanup auto-stop after 30 minutes

### API endpoints

Core:

- `POST /projects`
- `POST /agent/intent`
- `POST /agent/plan`
- `POST /agent/generate`
- `POST /agent/regenerate`
- `GET /projects/{project_id}`
- `GET /projects/{project_id}/files`

Preview:

- `POST /agent/preview/start?project_id=<id>`
- `POST /agent/preview/stop?project_id=<id>`
- `GET /agent/preview/status?project_id=<id>`

## Project Storage Model

Generated outputs are written to:

```text
projects/
  proj_<project_id>/
    meta.json
    ...generated files
```

`meta.json` includes preview lifecycle:

```json
{
  "project_id": "abc123",
  "prompt": "...",
  "intent": {},
  "plan": [],
  "status": "completed",
  "timestamps": {
    "created_at": "...",
    "updated_at": "...",
    "completed_at": "..."
  },
  "errors": [],
  "preview": {
    "status": "running",
    "port": 4012,
    "url": "http://localhost:4012",
    "container_name": "ai-coder-preview-proj_abc123",
    "last_started_at": "...",
    "last_activity_at": "...",
    "error": null
  }
}
```

## Preview Runner Image

Reusable runtime image: `ai-coder-preview-runner:latest`

- Base: Node 20
- Detects mounted app under `/workspace/frontend` (or `/workspace`)
- Runs:
  - `npm install --no-audit --no-fund`
  - `npm run dev -- --host 0.0.0.0 --port 3000`
  - fallback to `npm run build && npm run start` when no `dev` script

This image is built once and reused for every project preview container.

## n8n Workflow

Workflow file: `n8n/workflow.json`

Chain:

1. Webhook
2. Create project
3. Extract intent
4. Build plan
5. Generate code
6. Start preview container
7. Load project metadata
8. Respond to webhook

Reliability:

- retry enabled on each HTTP stage
- failure capture via `Error Trigger`
- explicit timeouts on HTTP nodes

Webhook URLs:

- Test: `http://localhost:5678/webhook-test/ai-coder`
- Production: `http://localhost:5678/webhook/ai-coder`

## Frontend Preview UX

The UI now supports:

- preview status indicator (`stopped | starting | running | error`)
- `Start` and `Stop` preview controls
- auto polling of preview status while runtime is active
- live iframe embed when preview is running
- regenerate flow that safely stops active preview before regeneration

## Run with Docker Compose

```bash
docker compose up --build
```

Services:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`
- n8n: `http://localhost:5678`
- Preview runner image/container (shared runtime base)

Important runtime wiring included in compose:

- backend mounts Docker socket: `/var/run/docker.sock`
- backend gets host project root via `AICODER_PREVIEW_PROJECTS_HOST_ROOT=${PWD}/projects`
- backend launches per-project preview containers from `ai-coder-preview-runner:latest`

## Local Development (Without Full Compose)

### Backend

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### n8n

```bash
docker compose up n8n -d
```

### Preview runner image

```bash
docker compose build preview-runner
```

## Smoke Test

```bash
curl -X POST http://localhost:5678/webhook-test/ai-coder \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Build a full-stack app with Next.js and FastAPI"}'
```

Then verify preview metadata and generated output:

```bash
ls -la projects
cat projects/proj_<project_id>/meta.json
```

You can also control preview directly:

```bash
curl -X POST "http://localhost:8000/agent/preview/start?project_id=<project_id>"
curl -X GET "http://localhost:8000/agent/preview/status?project_id=<project_id>"
curl -X POST "http://localhost:8000/agent/preview/stop?project_id=<project_id>"
```
