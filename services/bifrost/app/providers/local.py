import httpx

from app.config import settings
from app.providers.base import LLMProvider


class LocalProvider(LLMProvider):
    def __init__(self):
        self.client = httpx.AsyncClient(
            base_url=settings.local_model_url,
            timeout=120,
        )

    async def chat(self, messages: list[dict]) -> str:
        resp = await self.client.post("/v1/chat/completions", json={
            "model": settings.local_model_name,
            "messages": messages,
        })
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    async def list_models(self) -> list[str]:
        try:
            resp = await self.client.get("/v1/models")
            resp.raise_for_status()
            return [m["id"] for m in resp.json()["data"]]
        except Exception:
            return [settings.local_model_name]
