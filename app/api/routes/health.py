from fastapi import APIRouter
from app.models.common import HealthResponse, ReadyResponse
from app.services.xts_client import XTSClient

router = APIRouter()

@router.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(ok=True)

@router.get("/ready", response_model=ReadyResponse)
async def ready_check():
    try:
        async with XTSClient() as xts:
            connected = xts.is_session_valid
            token_age = xts.token_age_seconds
            
            return ReadyResponse(
                connected=connected,
                tokenAgeSec=token_age,
                ws={"orders": True}
            )
    except Exception:
        return ReadyResponse(
            connected=False,
            tokenAgeSec=0,
            ws={"orders": False}
        )