import asyncio
from collections.abc import Callable
from typing import Awaitable

from services.provider_types import ModelProviderError, ModelResult
from services.providers import (
    AnthropicProvider,
    GeminiProvider,
    OllamaCloudProvider,
    OpenAIProvider,
)


class ModelRouter:
    def __init__(self) -> None:
        self.providers = {
            "anthropic": AnthropicProvider(),
            "openai": OpenAIProvider(),
            "gemini": GeminiProvider(),
            "ollama": OllamaCloudProvider(),
        }
        self.dashboard_chain = ["anthropic", "openai", "gemini", "ollama"]
        self.slides_chain = ["anthropic", "gemini", "openai", "ollama"]

    async def _run_chain(
        self,
        chain: list[str],
        call: Callable[[str], Awaitable[ModelResult]],
        retries: int = 2,
    ) -> tuple[ModelResult, bool]:
        last_error: Exception | None = None
        fallback_used = False

        for i, provider_name in enumerate(chain):
            provider_failed = False
            for attempt in range(retries + 1):
                try:
                    result = await call(provider_name)
                    return result, fallback_used
                except Exception as exc:  # noqa: BLE001
                    last_error = exc
                    provider_failed = True
                    await asyncio.sleep(0.15 * (2**attempt))
            if provider_failed and i < len(chain) - 1:
                fallback_used = True

        raise ModelProviderError(f"All providers failed: {last_error}")

    async def generate_dashboard(self, prompt: str, context: dict) -> tuple[ModelResult, bool]:
        async def invoke(provider_name: str) -> ModelResult:
            return await self.providers[provider_name].generate_dashboard(prompt, context)

        return await self._run_chain(self.dashboard_chain, invoke)

    async def generate_slides(
        self, outline: str, design_system: dict | None
    ) -> tuple[ModelResult, bool]:
        async def invoke(provider_name: str) -> ModelResult:
            return await self.providers[provider_name].generate_slides(outline, design_system)

        return await self._run_chain(self.slides_chain, invoke)
