from __future__ import annotations

from backend.agent.llm_wrapper import LLMWrapper
from backend.models import IntentData


class IntentAgent:
    def __init__(self, llm: LLMWrapper) -> None:
        self.llm = llm

    async def run(self, prompt: str) -> IntentData:
        return await self.llm.extract_intent(prompt)
