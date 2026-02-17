from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class ProjectStatus(str, Enum):
    CREATED = "created"
    PLANNING = "planning"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


class PreviewStatus(str, Enum):
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    ERROR = "error"


class IntentData(BaseModel):
    summary: str
    project_type: str
    tech_stack: list[str] = Field(default_factory=list)
    features: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class FilePlanItem(BaseModel):
    path: str
    description: str
    language: str


class GeneratedFile(BaseModel):
    path: str
    content: str


class ProjectTimestamps(BaseModel):
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None


class PreviewMeta(BaseModel):
    status: PreviewStatus = PreviewStatus.STOPPED
    port: int | None = None
    url: str | None = None
    container_name: str | None = None
    last_started_at: datetime | None = None
    last_activity_at: datetime | None = None
    error: str | None = None


class ProjectMeta(BaseModel):
    project_id: str
    prompt: str
    intent: IntentData | None = None
    plan: list[FilePlanItem] | None = None
    status: ProjectStatus = ProjectStatus.CREATED
    timestamps: ProjectTimestamps
    errors: list[str] = Field(default_factory=list)
    preview: PreviewMeta = Field(default_factory=PreviewMeta)


class ProjectCreateRequest(BaseModel):
    prompt: str = Field(min_length=5, max_length=8000)


class IntentRequest(BaseModel):
    project_id: str
    prompt: str | None = Field(default=None, max_length=8000)


class PlanRequest(BaseModel):
    project_id: str


class GenerateRequest(BaseModel):
    project_id: str


class RegenerateRequest(BaseModel):
    project_id: str
    prompt: str | None = Field(default=None, max_length=8000)


class ProjectResponse(BaseModel):
    project: ProjectMeta


class StageResponse(BaseModel):
    project_id: str
    status: ProjectStatus
    intent: IntentData | None = None
    plan: list[FilePlanItem] | None = None
    generated_files: list[str] = Field(default_factory=list)


class ProjectFilesResponse(BaseModel):
    project_id: str
    status: ProjectStatus
    files: list[GeneratedFile] = Field(default_factory=list)


class PreviewResponse(BaseModel):
    project_id: str
    preview: PreviewMeta
