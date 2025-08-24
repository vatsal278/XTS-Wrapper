from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import verify_internal_token
from app.services.xts_client import XTSClient
from app.models.common import SessionRequest, SessionResponse, ReadyResponse

router = APIRouter()

@router.post("/login", response_model=SessionResponse)
async def create_session(
    request: SessionRequest,
    _: dict = Depends(verify_internal_token)
):
    async with XTSClient() as xts:
        try:
            result = await xts.login(force_refresh=request.forceRefresh)
            return SessionResponse(**result)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Session creation failed: {str(e)}")

@router.get("/status", response_model=ReadyResponse)
async def get_session_status(_: dict = Depends(verify_internal_token)):
    async with XTSClient() as xts:
        return ReadyResponse(
            connected=xts.is_session_valid,
            tokenAgeSec=xts.token_age_seconds,
            ws={"orders": True}
        )