from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from uuid import uuid4

from backend.models import GeneratedFile, ProjectMeta, ProjectStatus, ProjectTimestamps


class ProjectNotFoundError(FileNotFoundError):
    pass


class ProjectStorage:
    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self._write_lock = Lock()

    def create_project(self, prompt: str) -> ProjectMeta:
        project_id = uuid4().hex[:12]
        project_dir = self._project_dir(project_id)
        project_dir.mkdir(parents=True, exist_ok=False)

        now = datetime.now(timezone.utc)
        meta = ProjectMeta(
            project_id=project_id,
            prompt=prompt,
            status=ProjectStatus.CREATED,
            timestamps=ProjectTimestamps(created_at=now, updated_at=now),
            errors=[],
        )
        self.save_meta(project_id, meta)
        return meta

    def get_project(self, project_id: str) -> ProjectMeta:
        meta_path = self._meta_path(project_id)
        if not meta_path.exists():
            raise ProjectNotFoundError(f"Project '{project_id}' not found")
        payload = json.loads(meta_path.read_text(encoding="utf-8"))
        return ProjectMeta.model_validate(payload)

    def save_meta(self, project_id: str, meta: ProjectMeta) -> ProjectMeta:
        project_dir = self._project_dir(project_id)
        if not project_dir.exists():
            raise ProjectNotFoundError(f"Project '{project_id}' not found")

        meta_path = self._meta_path(project_id)
        self._atomic_write_json(meta_path, meta.model_dump(mode="json"))
        return meta

    def clear_generated_files(self, project_id: str) -> None:
        project_dir = self._project_dir(project_id)
        if not project_dir.exists():
            raise ProjectNotFoundError(f"Project '{project_id}' not found")

        for path in sorted(project_dir.rglob("*"), reverse=True):
            if path.name == "meta.json":
                continue
            if path.is_file():
                path.unlink()
            elif path.is_dir() and not any(path.iterdir()):
                path.rmdir()

    def write_files(self, project_id: str, files: dict[str, str]) -> list[str]:
        project_dir = self._project_dir(project_id)
        if not project_dir.exists():
            raise ProjectNotFoundError(f"Project '{project_id}' not found")

        written: list[str] = []
        for rel_path, content in files.items():
            normalized = Path(rel_path)
            target_path = (project_dir / normalized).resolve()
            if not str(target_path).startswith(str(project_dir.resolve())):
                raise ValueError(f"Invalid file path '{rel_path}'")

            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_text(content, encoding="utf-8")
            written.append(str(normalized).replace("\\", "/"))
        return sorted(written)

    def list_files(self, project_id: str, include_content: bool = True) -> list[GeneratedFile]:
        project_dir = self._project_dir(project_id)
        if not project_dir.exists():
            raise ProjectNotFoundError(f"Project '{project_id}' not found")

        files: list[GeneratedFile] = []
        for file_path in sorted(project_dir.rglob("*")):
            if not file_path.is_file() or file_path.name == "meta.json":
                continue
            rel = file_path.relative_to(project_dir).as_posix()
            content = file_path.read_text(encoding="utf-8") if include_content else ""
            files.append(GeneratedFile(path=rel, content=content))
        return files

    def list_project_ids(self) -> list[str]:
        project_ids: list[str] = []
        for child in sorted(self.root_dir.glob("proj_*")):
            if child.is_dir():
                project_ids.append(child.name.replace("proj_", "", 1))
        return project_ids

    def project_dir(self, project_id: str) -> Path:
        return self._project_dir(project_id)

    def _project_dir(self, project_id: str) -> Path:
        return self.root_dir / f"proj_{project_id}"

    def _meta_path(self, project_id: str) -> Path:
        return self._project_dir(project_id) / "meta.json"

    def _atomic_write_json(self, target_path: Path, data: dict) -> None:
        with self._write_lock:
            tmp_path = target_path.with_suffix(".tmp")
            tmp_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
            os.replace(tmp_path, target_path)
