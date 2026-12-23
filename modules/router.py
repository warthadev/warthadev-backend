# modules/router.py
from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/router", tags=["router"])


def _disabled() -> JSONResponse:
    return JSONResponse(
        status_code=410,
        content={
            "detail": "The shared router proxy is disabled. Use the authenticated, account-scoped Agent provider gateway."
        },
    )


@router.get("/models")
async def models():
    return _disabled()


@router.post("/chat/completions")
async def chat_completions():
    return _disabled()
