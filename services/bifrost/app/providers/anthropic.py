import httpx

from app.config import settings
from app.providers.base import LLMProvider


class AnthropicProvider(LLMProvider):
    def __init__(self):
        self.client = httpx.AsyncClient(
            base_url="https://api.anthropic.com/v1",
            headers={
                "x-api-key": settings.anthropic_api_key,
                "anthropic-version": "2023-06-01",
            },
            timeout=60,
        )

    async def chat(self, messages: list[dict]) -> str:
        system = None
        if messages and messages[0]["role"] == "system":
            system = messages.pop(0)["content"]

        body = {
            "model": "claude-3-5-sonnet-20241022",
            "max_tokens": 4096,
            "messages": messages,
        }
        if system:
            body["system"] = system

        resp = await self.client.post("/messages", json=body)
        resp.raise_for_status()
        return resp.json()["content"][0]["text"]

    async def list_models(self) -> list[str]:
        return ["claude-3-5-sonnet", "claude-3-opus", "claude-3-haiku"]
