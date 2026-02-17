from __future__ import annotations

from backend.agent.llm_wrapper import LLMWrapper
from backend.models import FilePlanItem, IntentData


class PlannerAgent:
    def __init__(self, llm: LLMWrapper) -> None:
        self.llm = llm

    async def run(self, prompt: str, intent: IntentData) -> list[FilePlanItem]:
        return await self.llm.build_plan(prompt=prompt, intent=intent)
