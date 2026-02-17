from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.agent.controller import AgentController
from backend.agent.generator import GeneratorAgent
from backend.agent.intent import IntentAgent
from backend.agent.llm_wrapper import get_llm_wrapper
from backend.agent.memory import MemoryModule
from backend.agent.planner import PlannerAgent
from backend.config import get_settings
from backend.models import (
    GenerateRequest,
    IntentRequest,
    PlanRequest,
    PreviewResponse,
    ProjectCreateRequest,
    ProjectFilesResponse,
    ProjectMeta,
    ProjectResponse,
    RegenerateRequest,
    StageResponse,
)
from backend.preview.manager import PreviewManager
from backend.storage.projects import ProjectNotFoundError, ProjectStorage

settings = get_settings()
logging.basicConfig(level=settings.log_level)
logger = logging.getLogger(__name__)

storage = ProjectStorage(root_dir=settings.project_storage_root)
memory = MemoryModule(storage=storage)
llm = get_llm_wrapper(settings.llm_provider)
controller = AgentController(
    memory=memory,
    intent_agent=IntentAgent(llm=llm),
    planner_agent=PlannerAgent(llm=llm),
    generator_agent=GeneratorAgent(llm=llm),
)
preview_manager = PreviewManager(settings=settings, storage=storage, memory=memory)

app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ProjectNotFoundError)
async def project_not_found_handler(_, exc: ProjectNotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def unexpected_exception_handler(_, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled application error", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.on_event("startup")
async def on_startup() -> None:
    await preview_manager.startup()


@app.on_event("shutdown")
async def on_shutdown() -> None:
    await preview_manager.shutdown()


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/projects", response_model=ProjectResponse)
async def create_project(payload: ProjectCreateRequest) -> ProjectResponse:
    meta = await controller.create_project(prompt=payload.prompt)
    return ProjectResponse(project=meta)


@app.post("/agent/intent", response_model=StageResponse)
async def agent_intent(payload: IntentRequest) -> StageResponse:
    try:
        return await controller.run_intent(project_id=payload.project_id, prompt=payload.prompt)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/agent/plan", response_model=StageResponse)
async def agent_plan(payload: PlanRequest) -> StageResponse:
    try:
        return await controller.run_plan(project_id=payload.project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/agent/generate", response_model=StageResponse)
async def agent_generate(payload: GenerateRequest) -> StageResponse:
    try:
        return await controller.run_generate(project_id=payload.project_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/agent/regenerate", response_model=StageResponse)
async def agent_regenerate(payload: RegenerateRequest) -> StageResponse:
    try:
        return await controller.regenerate(project_id=payload.project_id, prompt=payload.prompt)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str) -> ProjectResponse:
    meta: ProjectMeta = await controller.get_project(project_id=project_id)
    return ProjectResponse(project=meta)


@app.get("/projects/{project_id}/files", response_model=ProjectFilesResponse)
async def get_project_files(project_id: str) -> ProjectFilesResponse:
    return await controller.get_project_files(project_id=project_id)


@app.post("/agent/preview/start", response_model=PreviewResponse)
async def start_preview(project_id: str) -> PreviewResponse:
    normalized_project_id = _normalize_project_id(project_id)
    try:
        preview = await preview_manager.start(project_id=normalized_project_id)
        return PreviewResponse(project_id=normalized_project_id, preview=preview)
    except ProjectNotFoundError as exc:
        return JSONResponse(status_code=404, content={"error": str(exc)})
    except FileNotFoundError as exc:
        return JSONResponse(status_code=404, content={"error": str(exc)})
    except RuntimeError as exc:
        return JSONResponse(status_code=400, content={"error": str(exc)})
    except Exception:
        logger.exception("Preview start failed")
        return JSONResponse(status_code=500, content={"error": "Internal server error"})


@app.post("/agent/preview/stop", response_model=PreviewResponse)
async def stop_preview(project_id: str) -> PreviewResponse:
    normalized_project_id = _normalize_project_id(project_id)
    try:
        preview = await preview_manager.stop(project_id=normalized_project_id)
        return PreviewResponse(project_id=normalized_project_id, preview=preview)
    except ProjectNotFoundError as exc:
        return JSONResponse(status_code=404, content={"error": str(exc)})
    except RuntimeError as exc:
        return JSONResponse(status_code=400, content={"error": str(exc)})
    except Exception:
        logger.exception("Preview stop failed")
        return JSONResponse(status_code=500, content={"error": "Internal server error"})


@app.get("/agent/preview/status", response_model=PreviewResponse)
async def preview_status(project_id: str) -> PreviewResponse:
    normalized_project_id = _normalize_project_id(project_id)
    try:
        preview = await preview_manager.status(project_id=normalized_project_id)
        return PreviewResponse(project_id=normalized_project_id, preview=preview)
    except ProjectNotFoundError as exc:
        return JSONResponse(status_code=404, content={"error": str(exc)})
    except RuntimeError as exc:
        return JSONResponse(status_code=400, content={"error": str(exc)})
    except Exception:
        logger.exception("Preview status failed")
        return JSONResponse(status_code=500, content={"error": "Internal server error"})


def _normalize_project_id(project_id: str) -> str:
    normalized = project_id.strip()
    if normalized.startswith("proj_"):
        return normalized[5:]
    return normalized
