from fastapi import APIRouter, Depends, HTTPException
from typing import List
from app.core.auth import verify_internal_token
from app.services.xts_client import XTSClient
from app.models.positions import Position, Margins

router = APIRouter()

@router.get("", response_model=List[Position])
async def get_positions(_: dict = Depends(verify_internal_token)):
    try:
        async with XTSClient() as xts:
            response = await xts.get_positions()
            
            if response.get("type") != "success":
                raise Exception(f"Failed to fetch positions: {response}")
            
            positions_data = response.get("result", [])
            positions = []
            
            for pos_data in positions_data:
                position = Position(
                    exchangeInstrumentID=pos_data.get("ExchangeInstrumentID", 0),
                    symbol=pos_data.get("TradingSymbol", "").split()[0],
                    expiry=pos_data.get("ExpiryDate", ""),
                    strike=float(pos_data.get("StrikePrice", 0)) if pos_data.get("StrikePrice") else None,
                    optionType=pos_data.get("OptionType"),
                    netQty=int(pos_data.get("NetQuantity", 0)),
                    avgPrice=float(pos_data.get("AveragePrice", 0)),
                    productType=pos_data.get("ProductType", "NRML"),
                    pnl=float(pos_data.get("MTM", 0))
                )
                positions.append(position)
            
            return positions
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "POSITIONS_FETCH_ERROR",
                "message": str(e)
            }
        )

@router.get("/margins", response_model=Margins)
async def get_margins(_: dict = Depends(verify_internal_token)):
    try:
        async with XTSClient() as xts:
            response = await xts.get_balance()
            
            if response.get("type") != "success":
                raise Exception(f"Failed to fetch margins: {response}")
            
            balance_data = response.get("result", {})
            
            return Margins(
                available=float(balance_data.get("AvailableBalance", 0)),
                utilized=float(balance_data.get("UtilizedAmount", 0)),
                span=float(balance_data.get("SpanMargin", 0)),
                exposure=float(balance_data.get("ExposureMargin", 0))
            )
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "MARGINS_FETCH_ERROR",
                "message": str(e)
            }
        )