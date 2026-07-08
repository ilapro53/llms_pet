from fastapi import APIRouter

router = APIRouter(tags=["admin"])


@router.get("/providers")
async def list_providers():
    from app.routers.chat import providers
    return {"providers": list(providers.keys())}
