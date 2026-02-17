from __future__ import annotations

import asyncio
import logging
import os
import re
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

import docker
from docker.errors import APIError, DockerException, NotFound
from docker.models.containers import Container

from backend.agent.memory import MemoryModule
from backend.config import Settings
from backend.models import PreviewMeta, PreviewStatus
from backend.storage.projects import ProjectStorage

logger = logging.getLogger(__name__)


class PreviewManager:
    def __init__(
        self,
        settings: Settings,
        storage: ProjectStorage,
        memory: MemoryModule,
    ) -> None:
        self.settings = settings
        self.storage = storage
        self.memory = memory
        self._client: docker.DockerClient | None = None
        self._lock = threading.Lock()
        self._cleanup_task: asyncio.Task[None] | None = None
        self._shutdown_event = asyncio.Event()

    async def start(self, project_id: str) -> PreviewMeta:
        return await asyncio.to_thread(self._start_sync, project_id)

    async def stop(self, project_id: str, reason: str | None = None) -> PreviewMeta:
        return await asyncio.to_thread(self._stop_sync, project_id, reason)

    async def status(self, project_id: str) -> PreviewMeta:
        return await asyncio.to_thread(self._status_sync, project_id)

    async def startup(self) -> None:
        if self._cleanup_task and not self._cleanup_task.done():
            return
        self._shutdown_event.clear()
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def shutdown(self) -> None:
        self._shutdown_event.set()
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None

    def _start_sync(self, project_id: str) -> PreviewMeta:
        with self._lock:
            project_id = self._normalize_project_id(project_id)
            meta = self.memory.get_project(project_id=project_id)
            container_name = self._container_name(project_id)
            host_project_dir = self._host_project_dir(project_id)
            now = datetime.now(timezone.utc)

            try:
                existing = self._get_container(container_name=container_name, include_stopped=True)
            except RuntimeError as exc:
                preview = PreviewMeta(
                    status=PreviewStatus.ERROR,
                    port=None,
                    url=None,
                    container_name=container_name,
                    last_started_at=meta.preview.last_started_at,
                    last_activity_at=now,
                    error=str(exc),
                )
                self.memory.set_preview(project_id=project_id, preview=preview)
                raise
            if existing and existing.status == "running":
                port = self._extract_host_port(existing) or meta.preview.port
                preview = PreviewMeta(
                    status=PreviewStatus.RUNNING,
                    port=port,
                    url=self._build_url(port) if port else None,
                    container_name=container_name,
                    last_started_at=meta.preview.last_started_at or now,
                    last_activity_at=now,
                    error=None,
                )
                self.memory.set_preview(project_id=project_id, preview=preview)
                return preview

            if existing:
                removed = self._remove_container(existing)
                if not removed:
                    error = f"Failed to remove existing preview container '{container_name}'"
                    preview = PreviewMeta(
                        status=PreviewStatus.ERROR,
                        port=None,
                        url=None,
                        container_name=container_name,
                        last_started_at=now,
                        last_activity_at=now,
                        error=error,
                    )
                    self.memory.set_preview(project_id=project_id, preview=preview)
                    raise RuntimeError(error)

            try:
                self._ensure_preview_image_exists()
            except RuntimeError as exc:
                preview = PreviewMeta(
                    status=PreviewStatus.ERROR,
                    port=None,
                    url=None,
                    container_name=container_name,
                    last_started_at=now,
                    last_activity_at=now,
                    error=str(exc),
                )
                self.memory.set_preview(project_id=project_id, preview=preview)
                raise

            starting = PreviewMeta(
                status=PreviewStatus.STARTING,
                port=None,
                url=None,
                container_name=container_name,
                last_started_at=now,
                last_activity_at=now,
                error=None,
            )
            self.memory.set_preview(project_id=project_id, preview=starting)

            last_error: str | None = None
            for port in range(self.settings.preview_port_start, self.settings.preview_port_end + 1):
                container: Container | None = None
                try:
                    logger.info(
                        "Starting preview container",
                        extra={
                            "project_id": project_id,
                            "container_name": container_name,
                            "mount_host_path": str(host_project_dir),
                            "mount_container_path": "/workspace",
                            "host_port": port,
                            "container_port": self.settings.preview_container_port,
                            "image": self.settings.preview_runner_image,
                        },
                    )
                    container = self._docker_client().containers.run(
                        image=self.settings.preview_runner_image,
                        name=container_name,
                        detach=True,
                        auto_remove=False,
                        labels={
                            "ai.coder.preview": "true",
                            "ai.coder.project_id": project_id,
                        },
                        environment={
                            "PORT": str(self.settings.preview_container_port),
                            "WORKSPACE_DIR": "/workspace",
                        },
                        volumes={
                            str(host_project_dir): {
                                "bind": "/workspace",
                                "mode": "rw",
                            }
                        },
                        ports={
                            f"{self.settings.preview_container_port}/tcp": (
                                "0.0.0.0",
                                port,
                            )
                        },
                    )
                    self._wait_for_container_state(container, timeout_seconds=20)
                    container.reload()
                    if container.status != "running":
                        state_error = self._container_state_error(container)
                        if self._is_port_conflict(state_error):
                            logger.warning(
                                "Preview container encountered port conflict after create; retrying next port",
                                extra={
                                    "project_id": project_id,
                                    "container_name": container_name,
                                    "port": port,
                                    "state_error": state_error,
                                },
                            )
                            self._remove_container(container)
                            continue
                        startup_logs = self._safe_container_logs(container)
                        logger.error(
                            "Preview container failed to start",
                            extra={
                                "project_id": project_id,
                                "container_name": container_name,
                                "status": container.status,
                                "state_error": state_error,
                                "logs": startup_logs,
                            },
                        )
                        last_error = (
                            f"Preview container did not stay running (status={container.status}). "
                            f"State error: {state_error or 'n/a'}. Logs: {startup_logs}"
                        )
                        self._remove_container(container)
                        continue
                    if not self._wait_for_preview_ready(container, timeout_seconds=180):
                        startup_logs = self._safe_container_logs(container, tail=300)
                        logger.error(
                            "Preview container did not become ready in time",
                            extra={
                                "project_id": project_id,
                                "container_name": container_name,
                                "status": container.status,
                                "logs": startup_logs,
                            },
                        )
                        last_error = f"Preview runtime did not become ready. Logs: {startup_logs}"
                        self._remove_container(container)
                        continue

                    preview = PreviewMeta(
                        status=PreviewStatus.RUNNING,
                        port=port,
                        url=self._build_url(port),
                        container_name=container_name,
                        last_started_at=now,
                        last_activity_at=now,
                        error=None,
                    )
                    self.memory.set_preview(project_id=project_id, preview=preview)
                    logger.info(
                        "Started preview container",
                        extra={
                            "project_id": project_id,
                            "port": port,
                            "container": container_name,
                            "url": self._build_url(port),
                        },
                    )
                    return preview
                except APIError as exc:
                    error_message = self._stringify_docker_error(exc)
                    is_name_conflict = self._is_name_conflict(error_message)
                    is_port_conflict = self._is_port_conflict(error_message)

                    if is_name_conflict:
                        logger.warning(
                            "Preview container name conflict detected; attempting cleanup and retry",
                            extra={
                                "project_id": project_id,
                                "container_name": container_name,
                                "port": port,
                                "mount_host_path": str(host_project_dir),
                                "error": error_message,
                            },
                        )
                        removed = self._remove_conflicting_container(
                            container_name=container_name,
                            error_message=error_message,
                        )
                        if not removed:
                            last_error = (
                                f"{error_message} (failed to remove conflicting container automatically)"
                            )
                            break
                        continue
                    if is_port_conflict:
                        logger.warning(
                            "Preview host port conflict detected; retrying next port",
                            extra={
                                "project_id": project_id,
                                "container_name": container_name,
                                "port": port,
                                "mount_host_path": str(host_project_dir),
                                "error": error_message,
                            },
                        )
                        self._remove_container_by_name(container_name)
                        continue
                    logger.error(
                        "Docker API error while starting preview container",
                        extra={
                            "project_id": project_id,
                            "container_name": container_name,
                            "port": port,
                            "mount_host_path": str(host_project_dir),
                            "error": error_message,
                            "docker_explanation": str(exc.explanation),
                        },
                    )
                    logger.exception(
                        "Docker APIError details for preview startup",
                        extra={
                            "project_id": project_id,
                            "container_name": container_name,
                            "image": self.settings.preview_runner_image,
                            "host_port": port,
                            "project_mount_path": str(host_project_dir),
                        },
                    )
                    last_error = error_message
                    break
                except DockerException as exc:
                    logger.exception(
                        "Docker exception while starting preview container",
                        extra={
                            "project_id": project_id,
                            "container_name": container_name,
                            "port": port,
                            "mount_host_path": str(host_project_dir),
                        },
                    )
                    last_error = str(exc)
                    break
                except RuntimeError as exc:
                    logger.error(
                        "Runtime error while starting preview container",
                        extra={
                            "project_id": project_id,
                            "container_name": container_name,
                            "port": port,
                            "error": str(exc),
                        },
                    )
                    last_error = str(exc)
                    break
                finally:
                    # Clean up crashed containers that were created but are no longer running.
                    if container is not None:
                        try:
                            container.reload()
                            if container.status in {"exited", "dead", "removing"}:
                                self._remove_container(container)
                        except DockerException:
                            pass

            error = last_error or "No free preview ports available in configured range"
            preview = PreviewMeta(
                status=PreviewStatus.ERROR,
                port=None,
                url=None,
                container_name=container_name,
                last_started_at=now,
                last_activity_at=now,
                error=error,
            )
            self.memory.set_preview(project_id=project_id, preview=preview)
            raise RuntimeError(error)

    def _stop_sync(self, project_id: str, reason: str | None = None) -> PreviewMeta:
        with self._lock:
            project_id = self._normalize_project_id(project_id)
            return self._stop_locked(project_id=project_id, reason=reason)

    def _status_sync(self, project_id: str) -> PreviewMeta:
        with self._lock:
            project_id = self._normalize_project_id(project_id)
            meta = self.memory.get_project(project_id=project_id)
            container_name = self._container_name(project_id)
            now = datetime.now(timezone.utc)
            try:
                existing = self._get_container(container_name=container_name, include_stopped=True)
            except RuntimeError as exc:
                preview = PreviewMeta(
                    status=PreviewStatus.ERROR,
                    port=meta.preview.port,
                    url=meta.preview.url,
                    container_name=container_name,
                    last_started_at=meta.preview.last_started_at,
                    last_activity_at=now,
                    error=str(exc),
                )
                self.memory.set_preview(project_id=project_id, preview=preview)
                return preview

            if not existing:
                preview = meta.preview
                if preview.status in {PreviewStatus.RUNNING, PreviewStatus.STARTING}:
                    preview = PreviewMeta(
                        status=PreviewStatus.STOPPED,
                        port=None,
                        url=None,
                        container_name=container_name,
                        last_started_at=preview.last_started_at,
                        last_activity_at=now,
                        error=None,
                    )
                    self.memory.set_preview(project_id=project_id, preview=preview)
                return preview

            existing.reload()
            if existing.status == "running":
                port = self._extract_host_port(existing) or meta.preview.port
                preview = PreviewMeta(
                    status=PreviewStatus.RUNNING,
                    port=port,
                    url=self._build_url(port) if port else None,
                    container_name=container_name,
                    last_started_at=meta.preview.last_started_at or now,
                    last_activity_at=now,
                    error=None,
                )
                self.memory.set_preview(project_id=project_id, preview=preview)
                return preview

            if existing.status in {"created", "restarting"}:
                preview = PreviewMeta(
                    status=PreviewStatus.STARTING,
                    port=meta.preview.port,
                    url=meta.preview.url,
                    container_name=container_name,
                    last_started_at=meta.preview.last_started_at,
                    last_activity_at=now,
                    error=None,
                )
                self.memory.set_preview(project_id=project_id, preview=preview)
                return preview

            stopped = PreviewMeta(
                status=PreviewStatus.STOPPED,
                port=None,
                url=None,
                container_name=container_name,
                last_started_at=meta.preview.last_started_at,
                last_activity_at=now,
                error=None,
            )
            self.memory.set_preview(project_id=project_id, preview=stopped)
            return stopped

    async def _cleanup_loop(self) -> None:
        interval = max(10, self.settings.preview_cleanup_interval_seconds)
        while not self._shutdown_event.is_set():
            try:
                await asyncio.to_thread(self._cleanup_idle_previews_sync)
            except Exception as exc:  # noqa: BLE001
                logger.exception("Preview cleanup failed", exc_info=exc)
            try:
                await asyncio.wait_for(self._shutdown_event.wait(), timeout=interval)
            except asyncio.TimeoutError:
                continue

    def _cleanup_idle_previews_sync(self) -> None:
        with self._lock:
            now = datetime.now(timezone.utc)
            idle_timeout = timedelta(minutes=self.settings.preview_idle_timeout_minutes)

            for project_id in self.storage.list_project_ids():
                try:
                    meta = self.memory.get_project(project_id=project_id)
                except Exception:  # noqa: BLE001
                    continue

                preview = meta.preview
                if preview.status != PreviewStatus.RUNNING or not preview.last_activity_at:
                    continue
                if now - preview.last_activity_at <= idle_timeout:
                    continue

                logger.info(
                    "Auto-stopping idle preview container",
                    extra={"project_id": project_id},
                )
                self._stop_locked(project_id=project_id, reason="Idle timeout reached")

    def _stop_locked(self, project_id: str, reason: str | None = None) -> PreviewMeta:
        project_id = self._normalize_project_id(project_id)
        meta = self.memory.get_project(project_id=project_id)
        container_name = self._container_name(project_id)
        docker_error: str | None = None
        try:
            existing = self._get_container(container_name=container_name, include_stopped=True)
        except RuntimeError as exc:
            existing = None
            docker_error = str(exc)

        if existing:
            try:
                if existing.status == "running":
                    existing.stop(timeout=10)
            except DockerException:
                logger.exception(
                    "Failed to stop preview container gracefully",
                    extra={"project_id": project_id, "container_name": container_name},
                )
            self._remove_container(existing)

        now = datetime.now(timezone.utc)
        preview = PreviewMeta(
            status=PreviewStatus.STOPPED,
            port=None,
            url=None,
            container_name=container_name,
            last_started_at=meta.preview.last_started_at,
            last_activity_at=now,
            error=reason or docker_error,
        )
        self.memory.set_preview(project_id=project_id, preview=preview)
        return preview

    def _container_name(self, project_id: str) -> str:
        return f"ai-coder-preview-proj_{self._normalize_project_id(project_id)}"

    def _host_project_dir(self, project_id: str) -> Path:
        normalized = self._normalize_project_id(project_id)
        _ = self._container_project_dir(normalized)
        host_base = self.settings.preview_projects_host_root or self.storage.root_dir
        host_candidate = (host_base / f"proj_{normalized}").resolve()
        logger.info(
            "Resolved preview project paths",
            extra={
                "project_id": normalized,
                "container_project_dir": str((self.storage.root_dir / f'proj_{normalized}').resolve()),
                "host_project_dir": str(host_candidate),
            },
        )
        return host_candidate

    def _container_project_dir(self, project_id: str) -> Path:
        normalized = self._normalize_project_id(project_id)
        container_base = self.storage.root_dir
        candidate = (container_base / f"proj_{normalized}").resolve()
        if not candidate.exists():
            raise FileNotFoundError(f"Project directory not found for '{normalized}'")
        return candidate

    def _get_container(self, container_name: str, include_stopped: bool) -> Container | None:
        try:
            return self._docker_client().containers.get(container_name)
        except NotFound:
            if not include_stopped:
                return None
            containers = self._docker_client().containers.list(all=True, filters={"name": container_name})
            for container in containers:
                if container.name == container_name:
                    return container
            return None

    def _remove_container(self, container: Container) -> bool:
        try:
            container.remove(force=True)
            return True
        except NotFound:
            return True
        except DockerException as exc:
            logger.warning("Failed to remove preview container: %s", exc)
            return False

    def _extract_host_port(self, container: Container) -> int | None:
        try:
            container.reload()
            ports = container.attrs["NetworkSettings"]["Ports"]
            binding = ports.get(f"{self.settings.preview_container_port}/tcp")
            if not binding:
                return None
            return int(binding[0]["HostPort"])
        except Exception:  # noqa: BLE001
            return None

    def _build_url(self, port: int | None) -> str | None:
        if port is None:
            return None
        return f"{self.settings.preview_public_base_url}:{port}"

    def _is_port_conflict(self, error_message: str) -> bool:
        lowered = error_message.lower()
        return any(
            token in lowered
            for token in [
                "port is already allocated",
                "address already in use",
                "is already allocated",
                "bind",
                "failed programming external connectivity",
                "bind for 0.0.0.0",
            ]
        )

    def _is_name_conflict(self, error_message: str) -> bool:
        lowered = error_message.lower()
        return "container name" in lowered and "is already in use" in lowered

    def _stringify_docker_error(self, error: APIError) -> str:
        messages: list[str] = []
        explanation = error.explanation
        if isinstance(explanation, bytes):
            decoded = explanation.decode("utf-8", errors="replace").strip()
            if decoded:
                messages.append(decoded)
        elif isinstance(explanation, str):
            normalized = explanation.strip()
            if normalized:
                messages.append(normalized)

        fallback = str(error).strip()
        if fallback and fallback not in messages:
            messages.append(fallback)

        if messages:
            return " | ".join(messages)
        return repr(error)

    def _docker_client(self) -> docker.DockerClient:
        if self._client is not None:
            return self._client
        try:
            docker_host = self._docker_host()
            logger.info("Initializing Docker client", extra={"docker_host": docker_host})
            if docker_host.startswith("unix://"):
                socket_path = Path(urlparse(docker_host).path)
                if not socket_path.exists():
                    raise RuntimeError(
                        f"Docker socket is not mounted at '{socket_path}'. "
                        "Ensure /var/run/docker.sock is mounted into backend container."
                    )
            client = docker.from_env()
            client.ping()
            self._client = client
            return client
        except RuntimeError:
            raise
        except DockerException as exc:
            logger.exception("Docker client initialization failed")
            raise RuntimeError(f"Docker runtime is unavailable: {exc}") from exc

    def _ensure_preview_image_exists(self) -> None:
        client = self._docker_client()
        try:
            client.images.get(self.settings.preview_runner_image)
        except NotFound as exc:
            build_context = self._preview_runner_build_context()
            dockerfile_path = build_context / "Dockerfile"
            if not build_context.exists() or not dockerfile_path.exists():
                error = (
                    f"Preview image '{self.settings.preview_runner_image}' was not found and build context "
                    f"'{build_context}' is unavailable. Build/start preview-runner service first."
                )
                logger.error(error)
                raise RuntimeError(error) from exc

            logger.warning(
                "Preview image missing; attempting to build preview runner image",
                extra={
                    "image": self.settings.preview_runner_image,
                    "build_context": str(build_context),
                    "dockerfile": str(dockerfile_path),
                },
            )
            try:
                _, build_logs = client.images.build(
                    path=str(build_context),
                    dockerfile="Dockerfile",
                    tag=self.settings.preview_runner_image,
                    rm=True,
                )
                rendered_logs = self._render_build_logs(build_logs)
                logger.info(
                    "Preview runner image build completed",
                    extra={
                        "image": self.settings.preview_runner_image,
                        "build_context": str(build_context),
                        "build_logs": rendered_logs,
                    },
                )
            except DockerException as build_exc:
                logger.exception(
                    "Preview runner image build failed",
                    extra={
                        "image": self.settings.preview_runner_image,
                        "build_context": str(build_context),
                    },
                )
                raise RuntimeError(f"Failed to build preview image: {build_exc}") from build_exc
        except DockerException as exc:
            logger.exception("Failed to validate preview runner image")
            raise RuntimeError(f"Failed to validate preview image: {exc}") from exc

    def _wait_for_container_state(self, container: Container, timeout_seconds: int) -> None:
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            container.reload()
            if container.status == "running":
                time.sleep(2)
                container.reload()
                if container.status == "running":
                    return
            if container.status in {"exited", "dead", "removing"}:
                return
            time.sleep(0.5)

    def _safe_container_logs(self, container: Container, tail: int = 120) -> str:
        try:
            raw = container.logs(stdout=True, stderr=True, tail=tail)
            if isinstance(raw, bytes):
                return raw.decode("utf-8", errors="replace").strip()
            return str(raw).strip()
        except DockerException as exc:
            return f"<unavailable: {exc}>"

    def _wait_for_preview_ready(self, container: Container, timeout_seconds: int) -> bool:
        ready_markers = (
            "ready in",
            "ready on",
            "started server on",
            "listening on",
        )
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            try:
                container.reload()
                if container.status in {"exited", "dead", "removing"}:
                    return False
            except DockerException:
                return False

            logs = self._safe_container_logs(container, tail=200).lower()
            if any(marker in logs for marker in ready_markers):
                return True
            time.sleep(1)
        return False

    def _container_state_error(self, container: Container) -> str:
        try:
            container.reload()
            state = container.attrs.get("State", {})
            value = state.get("Error")
            if value is None:
                return ""
            return str(value)
        except DockerException:
            return ""

    def _docker_host(self) -> str:
        if self._client is not None:
            return str(self._client.api.base_url)
        return os.getenv("DOCKER_HOST", "unix:///var/run/docker.sock")

    def _normalize_project_id(self, project_id: str) -> str:
        normalized = project_id.strip()
        if normalized.startswith("proj_"):
            return normalized[5:]
        return normalized

    def _remove_container_by_name(self, container_name: str) -> bool:
        try:
            container = self._get_container(container_name=container_name, include_stopped=True)
        except RuntimeError:
            return False
        if not container:
            return True
        removed = self._remove_container(container)
        if not removed:
            logger.warning("Failed to remove conflicting container '%s'", container_name)
        return removed

    def _remove_conflicting_container(self, container_name: str, error_message: str) -> bool:
        removed_by_name = self._remove_container_by_name(container_name)
        removed_by_id = self._remove_conflict_container_from_error(error_message)
        removed_by_scan = self._remove_container_by_exact_name_scan(container_name)
        removed = removed_by_name or removed_by_id or removed_by_scan
        logger.warning(
            "Handled preview name-conflict cleanup",
            extra={
                "container_name": container_name,
                "removed_by_name": removed_by_name,
                "removed_by_id": removed_by_id,
                "removed_by_scan": removed_by_scan,
                "removed_any": removed,
            },
        )
        return removed

    def _remove_container_by_exact_name_scan(self, container_name: str) -> bool:
        try:
            containers = self._docker_client().containers.list(
                all=True,
                filters={"name": container_name},
            )
        except DockerException:
            return False
        removed_any = False
        for container in containers:
            if container.name != container_name:
                continue
            removed_any = self._remove_container(container) or removed_any
        return removed_any

    def _remove_conflict_container_from_error(self, error_message: str) -> bool:
        patterns = [
            re.compile(r'by container\s+"?([a-f0-9]{12,64})"?', re.IGNORECASE),
            re.compile(r'container\s+"?([a-f0-9]{12,64})"?', re.IGNORECASE),
        ]
        match = None
        for pattern in patterns:
            match = pattern.search(error_message)
            if match:
                break
        if not match:
            return False
        container_id = match.group(1)
        try:
            container = self._docker_client().containers.get(container_id)
        except (NotFound, DockerException):
            return False
        removed = self._remove_container(container)
        if removed:
            logger.info(
                "Removed conflicting container by id from Docker error payload",
                extra={"container_id": container_id},
            )
        return removed

    def _preview_runner_build_context(self) -> Path:
        return Path(__file__).resolve().parents[2] / "preview-runner"

    def _render_build_logs(self, build_logs: list[dict]) -> str:
        lines: list[str] = []
        for item in build_logs:
            if "stream" in item:
                message = str(item["stream"]).strip()
                if message:
                    lines.append(message)
            elif "errorDetail" in item:
                lines.append(str(item["errorDetail"]))
            elif "error" in item:
                lines.append(str(item["error"]))
        return " | ".join(lines[-25:])
