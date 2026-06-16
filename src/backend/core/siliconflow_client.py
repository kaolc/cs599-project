from __future__ import annotations

from typing import Any

import httpx

from src.backend.config import settings


class SiliconFlowError(RuntimeError):
    pass


class SiliconFlowClient:
    """Small OpenAI-compatible client for SiliconFlow chat and embeddings."""

    def __init__(self) -> None:
        if not settings.api_ready:
            raise SiliconFlowError("SILICONFLOW_API_KEY is not configured.")
        self.base_url = settings.siliconflow_base_url.rstrip("/")
        self.headers = {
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
            response = await client.post(f"{self.base_url}/chat/completions", headers=self.headers, json=payload)
        if response.status_code >= 400:
            raise SiliconFlowError(f"Chat request failed: {response.status_code} {response.text[:500]}")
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
            response = await client.post(f"{self.base_url}/embeddings", headers=self.headers, json=payload)
        if response.status_code >= 400:
            raise SiliconFlowError(f"Embedding request failed: {response.status_code} {response.text[:500]}")
        data = response.json()
        ordered = sorted(data["data"], key=lambda item: item["index"])
        return [item["embedding"] for item in ordered]
