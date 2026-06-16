from __future__ import annotations

from typing import Any

import httpx

from src.backend.config import settings


class ModelProviderError(RuntimeError):
    pass


SiliconFlowError = ModelProviderError


class ModelClient:
    """OpenAI-compatible client using DeepSeek official chat API and SiliconFlow embeddings."""

    def __init__(self) -> None:
        if not settings.llm_ready:
            raise ModelProviderError("DEEPSEEK_API_KEY is not configured.")
        if not settings.embedding_ready:
            raise ModelProviderError("SILICONFLOW_API_KEY is not configured for embeddings.")
        self.deepseek_base_url = settings.deepseek_base_url.rstrip("/")
        self.siliconflow_base_url = settings.siliconflow_base_url.rstrip("/")
        self.deepseek_headers = {
            "Authorization": f"Bearer {settings.deepseek_api_key}",
            "Content-Type": "application/json",
        }
        self.siliconflow_headers = {
            "Authorization": f"Bearer {settings.siliconflow_api_key}",
            "Content-Type": "application/json",
        }

    async def chat(self, messages: list[dict[str, str]], temperature: float = 0.2) -> str:
        payload: dict[str, Any] = {
            "model": settings.llm_model,
            "messages": messages,
            "temperature": temperature,
        }
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            response = await client.post(
                f"{self.deepseek_base_url}/chat/completions",
                headers=self.deepseek_headers,
                json=payload,
            )
        if response.status_code >= 400:
            raise ModelProviderError(f"DeepSeek chat request failed: {response.status_code} {response.text[:500]}")
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()

    async def embeddings(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        payload = {
            "model": settings.embedding_model,
            "input": texts,
            "encoding_format": "float",
        }
        async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
            response = await client.post(
                f"{self.siliconflow_base_url}/embeddings",
                headers=self.siliconflow_headers,
                json=payload,
            )
        if response.status_code >= 400:
            raise ModelProviderError(f"SiliconFlow embedding request failed: {response.status_code} {response.text[:500]}")
        data = response.json()
        ordered = sorted(data["data"], key=lambda item: item["index"])
        return [item["embedding"] for item in ordered]


SiliconFlowClient = ModelClient
