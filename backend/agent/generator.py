from __future__ import annotations

from backend.agent.llm_wrapper import LLMWrapper
from backend.models import FilePlanItem, IntentData


class GeneratorAgent:
    def __init__(self, llm: LLMWrapper) -> None:
        self.llm = llm

    async def run(
        self,
        prompt: str,
        intent: IntentData,
        plan: list[FilePlanItem],
    ) -> dict[str, str]:
        return await self.llm.generate_files(prompt=prompt, intent=intent, plan=plan)
