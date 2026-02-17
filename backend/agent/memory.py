from __future__ import annotations

from datetime import datetime, timezone

from backend.models import FilePlanItem, IntentData, PreviewMeta, ProjectMeta, ProjectStatus
from backend.storage.projects import ProjectStorage


class MemoryModule:
    def __init__(self, storage: ProjectStorage) -> None:
        self.storage = storage

    def create_project(self, prompt: str) -> ProjectMeta:
        return self.storage.create_project(prompt=prompt)

    def get_project(self, project_id: str) -> ProjectMeta:
        return self.storage.get_project(project_id=project_id)

    def set_prompt(self, project_id: str, prompt: str) -> ProjectMeta:
        meta = self.get_project(project_id)
        meta.prompt = prompt
        return self._touch_and_save(meta)

    def set_status(self, project_id: str, status: ProjectStatus) -> ProjectMeta:
        meta = self.get_project(project_id)
        meta.status = status
        if status != ProjectStatus.FAILED:
            meta.errors = []
        if status != ProjectStatus.COMPLETED:
            meta.timestamps.completed_at = None
        return self._touch_and_save(meta)

    def set_intent(self, project_id: str, intent: IntentData) -> ProjectMeta:
        meta = self.get_project(project_id)
        meta.intent = intent
        return self._touch_and_save(meta)

    def set_plan(self, project_id: str, plan: list[FilePlanItem]) -> ProjectMeta:
        meta = self.get_project(project_id)
        meta.plan = plan
        return self._touch_and_save(meta)

    def set_preview(self, project_id: str, preview: PreviewMeta) -> ProjectMeta:
        meta = self.get_project(project_id)
        meta.preview = preview
        return self._touch_and_save(meta)

    def mark_completed(self, project_id: str) -> ProjectMeta:
        meta = self.get_project(project_id)
        meta.status = ProjectStatus.COMPLETED
        meta.timestamps.updated_at = datetime.now(timezone.utc)
        meta.timestamps.completed_at = meta.timestamps.updated_at
        meta.errors = []
        return self.storage.save_meta(project_id=project_id, meta=meta)

    def mark_failed(self, project_id: str, error_message: str) -> ProjectMeta:
        meta = self.get_project(project_id)
        meta.status = ProjectStatus.FAILED
        meta.errors.append(error_message)
        meta.timestamps.completed_at = None
        return self._touch_and_save(meta)

    def clear_generated_files(self, project_id: str) -> None:
        self.storage.clear_generated_files(project_id=project_id)

    def persist_generated_files(self, project_id: str, files: dict[str, str]) -> list[str]:
        return self.storage.write_files(project_id=project_id, files=files)

    def _touch_and_save(self, meta: ProjectMeta) -> ProjectMeta:
        meta.timestamps.updated_at = datetime.now(timezone.utc)
        return self.storage.save_meta(project_id=meta.project_id, meta=meta)
