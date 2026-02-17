from __future__ import annotations

from backend.agent.generator import GeneratorAgent
from backend.agent.intent import IntentAgent
from backend.agent.memory import MemoryModule
from backend.agent.planner import PlannerAgent
from backend.models import (
    ProjectMeta,
    ProjectStatus,
    ProjectFilesResponse,
    StageResponse,
)
from backend.storage.projects import ProjectNotFoundError


class AgentController:
    def __init__(
        self,
        memory: MemoryModule,
        intent_agent: IntentAgent,
        planner_agent: PlannerAgent,
        generator_agent: GeneratorAgent,
    ) -> None:
        self.memory = memory
        self.intent_agent = intent_agent
        self.planner_agent = planner_agent
        self.generator_agent = generator_agent

    async def create_project(self, prompt: str) -> ProjectMeta:
        return self.memory.create_project(prompt=prompt)

    async def run_intent(self, project_id: str, prompt: str | None = None) -> StageResponse:
        try:
            if prompt is not None:
                self.memory.set_prompt(project_id=project_id, prompt=prompt)

            meta = self.memory.get_project(project_id=project_id)
            self.memory.set_status(project_id=project_id, status=ProjectStatus.PLANNING)
            intent = await self.intent_agent.run(prompt=meta.prompt)
            updated = self.memory.set_intent(project_id=project_id, intent=intent)

            return StageResponse(
                project_id=project_id,
                status=updated.status,
                intent=updated.intent,
            )
        except ProjectNotFoundError:
            raise
        except Exception as exc:
            self.memory.mark_failed(project_id=project_id, error_message=str(exc))
            raise

    async def run_plan(self, project_id: str) -> StageResponse:
        try:
            meta = self.memory.get_project(project_id=project_id)
            if not meta.intent:
                raise ValueError("Intent is missing. Run /agent/intent first.")

            self.memory.set_status(project_id=project_id, status=ProjectStatus.PLANNING)
            plan = await self.planner_agent.run(prompt=meta.prompt, intent=meta.intent)
            updated = self.memory.set_plan(project_id=project_id, plan=plan)

            return StageResponse(
                project_id=project_id,
                status=updated.status,
                intent=updated.intent,
                plan=updated.plan,
            )
        except ProjectNotFoundError:
            raise
        except Exception as exc:
            self.memory.mark_failed(project_id=project_id, error_message=str(exc))
            raise

    async def run_generate(self, project_id: str) -> StageResponse:
        try:
            meta = self.memory.get_project(project_id=project_id)
            if not meta.intent:
                raise ValueError("Intent is missing. Run /agent/intent first.")
            if not meta.plan:
                raise ValueError("Plan is missing. Run /agent/plan first.")

            self.memory.set_status(project_id=project_id, status=ProjectStatus.GENERATING)
            files = await self.generator_agent.run(
                prompt=meta.prompt,
                intent=meta.intent,
                plan=meta.plan,
            )
            written = self.memory.persist_generated_files(project_id=project_id, files=files)
            completed = self.memory.mark_completed(project_id=project_id)

            return StageResponse(
                project_id=project_id,
                status=completed.status,
                intent=completed.intent,
                plan=completed.plan,
                generated_files=written,
            )
        except ProjectNotFoundError:
            raise
        except Exception as exc:
            self.memory.mark_failed(project_id=project_id, error_message=str(exc))
            raise

    async def regenerate(self, project_id: str, prompt: str | None = None) -> StageResponse:
        try:
            if prompt is not None:
                self.memory.set_prompt(project_id=project_id, prompt=prompt)

            self.memory.clear_generated_files(project_id=project_id)
            await self.run_intent(project_id=project_id)
            await self.run_plan(project_id=project_id)
            return await self.run_generate(project_id=project_id)
        except ProjectNotFoundError:
            raise
        except Exception as exc:
            self.memory.mark_failed(project_id=project_id, error_message=str(exc))
            raise

    async def get_project(self, project_id: str) -> ProjectMeta:
        return self.memory.get_project(project_id=project_id)

    async def get_project_files(self, project_id: str) -> ProjectFilesResponse:
        meta = self.memory.get_project(project_id=project_id)
        files = self.memory.storage.list_files(project_id=project_id, include_content=True)
        return ProjectFilesResponse(project_id=project_id, status=meta.status, files=files)
