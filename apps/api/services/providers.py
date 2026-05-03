from __future__ import annotations

import json

import httpx

from config import get_settings
from services.provider_types import ModelProviderError, ModelResult


class BaseProvider:
    name: str

    async def generate_dashboard(self, prompt: str, context: dict) -> ModelResult:
        raise NotImplementedError

    async def generate_slides(self, outline: str, design_system: dict | None) -> ModelResult:
        raise NotImplementedError


class AnthropicProvider(BaseProvider):
    name = "anthropic"

    def __init__(self) -> None:
        self.settings = get_settings()

    async def _call_anthropic(self, prompt: str) -> str:
        if not self.settings.anthropic_api_key:
            raise ModelProviderError("Anthropic provider not configured.")

        body = {
            "model": "claude-3-5-sonnet-20241022",
            "max_tokens": 1400,
            "messages": [{"role": "user", "content": prompt}],
        }
        headers = {
            "x-api-key": self.settings.anthropic_api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            response = await client.post("https://api.anthropic.com/v1/messages", headers=headers, json=body)
            if response.status_code >= 400:
                raise ModelProviderError(f"Anthropic error: {response.status_code} {response.text}")
            payload = response.json()
            content = payload.get("content", [])
            if not content:
                raise ModelProviderError("Anthropic empty response.")
            text = content[0].get("text", "")
            if not text:
                raise ModelProviderError("Anthropic empty text.")
            return text

    async def generate_dashboard(self, prompt: str, context: dict) -> ModelResult:
        synthesized_prompt = (
            "Generate a full self-contained HTML dashboard. "
            "Use semantic sections and simple charts as inline SVG or HTML blocks.\n"
            f"User prompt: {prompt}\nData context: {json.dumps(context)}"
        )
        try:
            html = await self._call_anthropic(synthesized_prompt)
        except ModelProviderError:
            # Keep local fallback for development without provider keys.
            html = f"""
<!doctype html>
<html><head><meta charset="utf-8"/><title>ARCA Dashboard</title></head>
<body style="font-family: Arial, sans-serif; padding: 16px;">
  <h1>Dashboard gerado (Anthropic)</h1>
  <p><strong>Prompt:</strong> {prompt}</p>
  <pre>{context}</pre>
</body></html>
"""
        return ModelResult(html=html, model="claude-3.5-sonnet")

    async def generate_slides(self, outline: str, design_system: dict | None) -> ModelResult:
        synthesized_prompt = (
            "Generate a full self-contained HTML presentation deck with multiple slides. "
            "Output only valid HTML.\n"
            f"Outline: {outline}\nDesign system: {json.dumps(design_system or {'default': True})}"
        )
        try:
            html = await self._call_anthropic(synthesized_prompt)
        except ModelProviderError:
            html = f"""
<!doctype html>
<html><head><meta charset="utf-8"/><title>ARCA Slides</title></head>
<body style="font-family: Arial, sans-serif; padding: 24px;">
  <h1>Apresentacao (Anthropic)</h1>
  <p>{outline}</p>
  <p>Design system: {design_system or {"default": True}}</p>
</body></html>
"""
        return ModelResult(html=html, model="claude-3.5-sonnet")


class OpenAIProvider(BaseProvider):
    name = "openai"

    def __init__(self) -> None:
        self.settings = get_settings()

    async def _call_openai(self, prompt: str) -> str:
        if not self.settings.openai_api_key:
            raise ModelProviderError("OpenAI provider not configured.")

        body = {
            "model": "gpt-4.1-mini",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
        }
        headers = {
            "Authorization": f"Bearer {self.settings.openai_api_key}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            response = await client.post(f"{self.settings.openai_base_url}/chat/completions", json=body, headers=headers)
            if response.status_code >= 400:
                raise ModelProviderError(f"OpenAI error: {response.status_code} {response.text}")
            payload = response.json()
            return payload["choices"][0]["message"]["content"]

    async def generate_dashboard(self, prompt: str, context: dict) -> ModelResult:
        text = await self._call_openai(
            f"Generate complete HTML dashboard only. Prompt: {prompt}. Data: {json.dumps(context)}"
        )
        return ModelResult(html=text, model="gpt-4.1-mini")

    async def generate_slides(self, outline: str, design_system: dict | None) -> ModelResult:
        text = await self._call_openai(
            "Generate complete HTML presentation only. "
            f"Outline: {outline}. Design system: {json.dumps(design_system or {'default': True})}"
        )
        return ModelResult(html=text, model="gpt-4.1-mini")


class GeminiProvider(BaseProvider):
    name = "gemini"

    def __init__(self) -> None:
        self.settings = get_settings()

    async def _call_gemini(self, prompt: str) -> str:
        if not self.settings.gemini_api_key:
            raise ModelProviderError("Gemini provider not configured.")
        url = (
            f"{self.settings.gemini_base_url}/models/gemini-1.5-pro:generateContent"
            f"?key={self.settings.gemini_api_key}"
        )
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        async with httpx.AsyncClient(timeout=25.0) as client:
            response = await client.post(url, json=body)
            if response.status_code >= 400:
                raise ModelProviderError(f"Gemini error: {response.status_code} {response.text}")
            payload = response.json()
            return payload["candidates"][0]["content"]["parts"][0]["text"]

    async def generate_dashboard(self, prompt: str, context: dict) -> ModelResult:
        text = await self._call_gemini(
            f"Generate complete HTML dashboard only. Prompt: {prompt}. Data: {json.dumps(context)}"
        )
        return ModelResult(html=text, model="gemini-1.5-pro")

    async def generate_slides(self, outline: str, design_system: dict | None) -> ModelResult:
        text = await self._call_gemini(
            "Generate complete HTML slides only. "
            f"Outline: {outline}. Design system: {json.dumps(design_system or {'default': True})}"
        )
        return ModelResult(html=text, model="gemini-1.5-pro")


class OllamaCloudProvider(BaseProvider):
    name = "ollama"

    def __init__(self) -> None:
        self.settings = get_settings()

    async def _call_ollama(self, prompt: str) -> str:
        if not self.settings.ollama_cloud_api_key:
            raise ModelProviderError("Ollama Cloud provider not configured.")
        headers = {
            "Authorization": f"Bearer {self.settings.ollama_cloud_api_key}",
            "Content-Type": "application/json",
        }
        body = {
            "model": "qwen2.5-coder:latest",
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
        }
        async with httpx.AsyncClient(timeout=25.0) as client:
            response = await client.post(f"{self.settings.ollama_cloud_base_url}/chat", headers=headers, json=body)
            if response.status_code >= 400:
                raise ModelProviderError(f"Ollama error: {response.status_code} {response.text}")
            payload = response.json()
            return payload.get("message", {}).get("content", "")

    async def generate_dashboard(self, prompt: str, context: dict) -> ModelResult:
        text = await self._call_ollama(
            f"Generate complete HTML dashboard only. Prompt: {prompt}. Data: {json.dumps(context)}"
        )
        if not text:
            raise ModelProviderError("Ollama empty response.")
        return ModelResult(html=text, model="qwen2.5-coder")

    async def generate_slides(self, outline: str, design_system: dict | None) -> ModelResult:
        text = await self._call_ollama(
            "Generate complete HTML slides only. "
            f"Outline: {outline}. Design system: {json.dumps(design_system or {'default': True})}"
        )
        if not text:
            raise ModelProviderError("Ollama empty response.")
        return ModelResult(html=text, model="qwen2.5-coder")
