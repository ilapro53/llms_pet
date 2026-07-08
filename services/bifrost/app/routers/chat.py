from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.providers.base import LLMProvider
from app.providers.openai import OpenAIProvider
from app.providers.anthropic import AnthropicProvider
from app.providers.local import LocalProvider

router = APIRouter(tags=["chat"])

providers: dict[str, LLMProvider] = {}


def init():
    from app.config import settings
    if settings.openai_api_key:
        providers["openai"] = OpenAIProvider()
    if settings.anthropic_api_key:
        providers["anthropic"] = AnthropicProvider()
    providers["local"] = LocalProvider()


class ChatRequest(BaseModel):
    model: str = "gpt-4o-mini"
    messages: list[dict]
    stream: bool = False


class ChatResponse(BaseModel):
    model: str
    provider: str
    content: str


@router.post("/chat/completions")
async def chat_completions(req: ChatRequest):
    provider_name = _resolve_provider(req.model)
    provider = providers.get(provider_name)
    if not provider:
        raise HTTPException(400, f"No provider for model: {req.model}")

    content = await provider.chat(req.messages)
    return ChatResponse(model=req.model, provider=provider_name, content=content)


@router.get("/models")
async def list_models():
    result = []
    for name, provider in providers.items():
        result.extend(await provider.list_models())
    return {"models": result}


def _resolve_provider(model: str) -> str:
    if model.startswith("gpt"):
        return "openai"
    if model.startswith("claude"):
        return "anthropic"
    return "local"
