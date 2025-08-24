from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import verify_internal_token
from app.core.config import get_settings
from app.models.common import SuccessResponse

router = APIRouter()
settings = get_settings()

# Global admin state
_admin_state = {
    "trading_paused": False
}

@router.post("/pause", response_model=SuccessResponse)
async def pause_trading(_: dict = Depends(verify_internal_token)):
    _admin_state["trading_paused"] = True
    return SuccessResponse(
        status="ok",
        message="Trading paused - no new orders will be accepted"
    )

@router.post("/resume", response_model=SuccessResponse)
async def resume_trading(_: dict = Depends(verify_internal_token)):
    _admin_state["trading_paused"] = False
    return SuccessResponse(
        status="ok", 
        message="Trading resumed - new orders will be accepted"
    )

@router.get("/status")
async def get_admin_status(_: dict = Depends(verify_internal_token)):
    return {
        "trading_paused": _admin_state["trading_paused"],
        "rate_limit_per_second": settings.RATE_LIMIT_PER_SECOND,
        "max_retry_attempts": settings.MAX_RETRY_ATTEMPTS
    }

@router.post("/flatten")
async def flatten_positions(_: dict = Depends(verify_internal_token)):
    # TODO: Implement position flattening logic
    # 1. Cancel all open orders
    # 2. Get current positions
    # 3. Place market orders to close all positions
    raise HTTPException(
        status_code=501,
        detail={
            "error": "NOT_IMPLEMENTED",
            "message": "Position flattening not yet implemented"
        }
    )