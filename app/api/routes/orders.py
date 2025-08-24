from fastapi import APIRouter, Depends, HTTPException, Path
from typing import List, Optional
from app.core.auth import verify_internal_token
from app.services.order_manager import order_manager
from app.models.orders import (
    OrderRequest, OrderResponse, OrderDetails, OrderModifyRequest,
    StraddleRequest, TradeInfo
)

router = APIRouter()

@router.post("", response_model=OrderResponse, status_code=201)
async def place_order(
    order_request: OrderRequest,
    _: dict = Depends(verify_internal_token)
):
    try:
        return await order_manager.place_order(order_request)
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "ORDER_PLACEMENT_FAILED",
                "message": str(e),
                "orderId": None
            }
        )

@router.post("/straddle", response_model=List[OrderResponse], status_code=201)
async def place_straddle(
    straddle_request: StraddleRequest,
    _: dict = Depends(verify_internal_token)
):
    responses = []
    placed_orders = []
    
    try:
        for leg in straddle_request.legs:
            try:
                response = await order_manager.place_order(leg)
                responses.append(response)
                placed_orders.append(response.orderId)
            except Exception as e:
                if straddle_request.atomic:
                    # Cancel previously placed orders in this straddle
                    for order_id in placed_orders:
                        await order_manager.cancel_order(order_id)
                
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error": "STRADDLE_PLACEMENT_FAILED",
                        "message": f"Failed to place leg: {str(e)}",
                        "atomic": straddle_request.atomic,
                        "successfulLegs": len(placed_orders)
                    }
                )
        
        return responses
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "error": "STRADDLE_ERROR",
                "message": str(e)
            }
        )

@router.get("/{order_id}", response_model=OrderDetails)
async def get_order(
    order_id: str = Path(..., description="Order ID"),
    _: dict = Depends(verify_internal_token)
):
    order = await order_manager.get_order(order_id)
    if not order:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "ORDER_NOT_FOUND",
                "message": f"Order {order_id} not found"
            }
        )
    return order

@router.get("", response_model=List[OrderDetails])
async def get_orders(_: dict = Depends(verify_internal_token)):
    return await order_manager.get_all_orders()

@router.post("/{order_id}/modify")
async def modify_order(
    order_id: str = Path(..., description="Order ID"),
    modify_request: OrderModifyRequest = ...,
    _: dict = Depends(verify_internal_token)
):
    order = await order_manager.get_order(order_id)
    if not order:
        raise HTTPException(
            status_code=404,
            detail={
                "error": "ORDER_NOT_FOUND",
                "message": f"Order {order_id} not found"
            }
        )
    
    # TODO: Implement order modification logic
    raise HTTPException(
        status_code=501,
        detail={
            "error": "NOT_IMPLEMENTED",
            "message": "Order modification not yet implemented"
        }
    )

@router.post("/{order_id}/cancel")
async def cancel_order(
    order_id: str = Path(..., description="Order ID"),
    _: dict = Depends(verify_internal_token)
):
    success = await order_manager.cancel_order(order_id)
    if not success:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "CANCELLATION_FAILED",
                "message": f"Failed to cancel order {order_id}"
            }
        )
    
    return {"status": "ok", "message": f"Order {order_id} cancelled successfully"}

@router.post("/{order_id}/cancel-oco")
async def cancel_oco(
    order_id: str = Path(..., description="Parent Order ID"),
    cancel_parent: bool = False,
    _: dict = Depends(verify_internal_token)
):
    # TODO: Implement OCO cancellation logic
    raise HTTPException(
        status_code=501,
        detail={
            "error": "NOT_IMPLEMENTED", 
            "message": "OCO cancellation not yet implemented"
        }
    )

@router.get("/trades", response_model=List[TradeInfo])
async def get_trades(_: dict = Depends(verify_internal_token)):
    # TODO: Implement trade retrieval
    raise HTTPException(
        status_code=501,
        detail={
            "error": "NOT_IMPLEMENTED",
            "message": "Trade retrieval not yet implemented"
        }
    )