import httpx

from app.config import settings
from app.providers.base import LLMProvider


class OpenAIProvider(LLMProvider):
    def __init__(self):
        self.client = httpx.AsyncClient(
            base_url=settings.openai_base_url,
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            timeout=60,
        )

    async def chat(self, messages: list[dict]) -> str:
        resp = await self.client.post("/chat/completions", json={
            "model": "gpt-4o-mini",
            "messages": messages,
        })
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    async def list_models(self) -> list[str]:
        return ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo"]
