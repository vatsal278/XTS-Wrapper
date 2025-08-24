from fastapi import APIRouter, Depends, HTTPException, Query
from app.core.auth import verify_internal_token
from app.services.instrument_cache import instrument_cache
from app.models.instruments import InstrumentResolveRequest, InstrumentInfo, ExpiriesResponse

router = APIRouter()

@router.post("/resolve", response_model=InstrumentInfo)
async def resolve_instrument(
    request: InstrumentResolveRequest,
    _: dict = Depends(verify_internal_token)
):
    try:
        instrument = await instrument_cache.get_instrument_by_details(
            exchange_segment=request.exchangeSegment,
            symbol=request.symbol,
            expiry=request.expiry,
            strike=request.strike,
            option_type=request.optionType.value
        )
        
        if not instrument:
            raise HTTPException(
                status_code=404, 
                detail={
                    "error": "INVALID_INSTRUMENT",
                    "message": f"Instrument not found: {request.symbol} {request.expiry} {request.strike} {request.optionType}"
                }
            )
        
        return instrument
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "INSTRUMENT_RESOLUTION_ERROR",
                "message": f"Failed to resolve instrument: {str(e)}"
            }
        )

@router.get("/expiries", response_model=ExpiriesResponse)
async def get_expiries(
    symbol: str = Query(..., description="Symbol to get expiries for"),
    _: dict = Depends(verify_internal_token)
):
    try:
        expiries = await instrument_cache.get_expiries_for_symbol("NSEFO", symbol.upper())
        
        return ExpiriesResponse(
            symbol=symbol.upper(),
            expiries=expiries
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "EXPIRY_FETCH_ERROR", 
                "message": f"Failed to get expiries: {str(e)}"
            }
        )

@router.post("/seed")
async def seed_instruments(_: dict = Depends(verify_internal_token)):
    try:
        await instrument_cache._load_instruments("NSEFO")
        return {"status": "ok", "message": "Instruments cache refreshed"}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "SEED_ERROR",
                "message": f"Failed to seed instruments: {str(e)}"
            }
        )