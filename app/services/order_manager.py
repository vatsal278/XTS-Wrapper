import asyncio
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime
import structlog
from app.services.xts_client import XTSClient
from app.models.orders import (
    OrderRequest, OrderResponse, OrderDetails, OrderStatus, 
    ChildOrderInfo, OrderType, OrderSide, TradeInfo
)
from app.core.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()

class OrderManager:
    def __init__(self):
        self._orders: Dict[str, OrderDetails] = {}
        self._client_order_cache: Dict[str, str] = {}  # clientOrderId -> orderId
        self._broker_order_cache: Dict[str, str] = {}  # brokerOrderId -> orderId
        self._oco_groups: Dict[str, List[str]] = {}  # parent -> [sl, tp]
        self._lock = asyncio.Lock()
    
    async def place_order(self, order_request: OrderRequest) -> OrderResponse:
        if settings.ADMIN_PAUSE_TRADING:
            raise Exception("Trading is currently paused")
        
        async with self._lock:
            # Check idempotency
            if order_request.clientOrderId in self._client_order_cache:
                order_id = self._client_order_cache[order_request.clientOrderId]
                existing_order = self._orders[order_id]
                return self._build_order_response(existing_order)
        
        # Generate unique order ID
        order_id = f"order_{uuid.uuid4().hex[:8]}"
        
        try:
            async with XTSClient() as xts:
                # Place main order
                xts_order_data = self._build_xts_order_data(order_request)
                response = await xts.place_order(xts_order_data)
                
                if response.get("type") != "success":
                    raise Exception(f"XTS order placement failed: {response}")
                
                result = response["result"]
                broker_order_id = result.get("AppOrderID", "")
                
                # Create order details
                order_details = OrderDetails(
                    orderId=order_id,
                    brokerOrderId=broker_order_id,
                    clientOrderId=order_request.clientOrderId,
                    exchangeInstrumentID=order_request.exchangeInstrumentID,
                    side=order_request.side,
                    quantity=order_request.quantity,
                    filledQty=0,
                    status=OrderStatus.ACK,
                    orderType=order_request.orderType,
                    limitPrice=order_request.limitPrice,
                    stopPrice=order_request.stopPrice,
                    productType=order_request.productType,
                    timeInForce=order_request.timeInForce,
                    remarks=order_request.remarks,
                    children=[],
                    lastUpdate=datetime.now()
                )
                
                # Store order
                async with self._lock:
                    self._orders[order_id] = order_details
                    self._client_order_cache[order_request.clientOrderId] = order_id
                    self._broker_order_cache[broker_order_id] = order_id
                
                # Place SL/TP orders if requested
                children = []
                if order_request.attachSL or order_request.attachTP:
                    children = await self._place_child_orders(
                        order_id, order_request, order_details
                    )
                    order_details.children = children
                
                logger.info("Order placed successfully", 
                          order_id=order_id, 
                          broker_order_id=broker_order_id,
                          client_order_id=order_request.clientOrderId)
                
                return OrderResponse(
                    orderId=order_id,
                    brokerOrderId=broker_order_id,
                    status=OrderStatus.ACK,
                    children=children
                )
                
        except Exception as e:
            logger.error("Order placement failed", 
                        client_order_id=order_request.clientOrderId,
                        error=str(e))
            raise
    
    async def _place_child_orders(
        self, 
        parent_order_id: str, 
        order_request: OrderRequest,
        parent_details: OrderDetails
    ) -> List[ChildOrderInfo]:
        children = []
        
        try:
            async with XTSClient() as xts:
                # Place SL order
                if order_request.attachSL:
                    sl_order_id = f"sl_{uuid.uuid4().hex[:8]}"
                    sl_data = self._build_sl_order_data(order_request, parent_details)
                    
                    sl_response = await xts.place_order(sl_data)
                    if sl_response.get("type") == "success":
                        sl_broker_id = sl_response["result"].get("AppOrderID", "")
                        children.append(ChildOrderInfo(
                            kind="SL",
                            orderId=sl_order_id,
                            brokerOrderId=sl_broker_id,
                            status=OrderStatus.ACK
                        ))
                        
                        # Store SL order details
                        sl_details = OrderDetails(
                            orderId=sl_order_id,
                            brokerOrderId=sl_broker_id,
                            clientOrderId=f"{order_request.clientOrderId}_SL",
                            exchangeInstrumentID=order_request.exchangeInstrumentID,
                            side=OrderSide.BUY if order_request.side == OrderSide.SELL else OrderSide.SELL,
                            quantity=order_request.quantity,
                            filledQty=0,
                            status=OrderStatus.ACK,
                            orderType=order_request.slOrderType or OrderType.STOP,
                            limitPrice=order_request.slLimitPrice,
                            stopPrice=order_request.slTriggerPrice,
                            productType=order_request.productType,
                            timeInForce=order_request.timeInForce,
                            remarks=f"SL for {parent_order_id}",
                            children=[],
                            lastUpdate=datetime.now()
                        )
                        
                        async with self._lock:
                            self._orders[sl_order_id] = sl_details
                            self._broker_order_cache[sl_broker_id] = sl_order_id
                
                # Place TP order
                if order_request.attachTP:
                    tp_order_id = f"tp_{uuid.uuid4().hex[:8]}"
                    tp_data = self._build_tp_order_data(order_request, parent_details)
                    
                    tp_response = await xts.place_order(tp_data)
                    if tp_response.get("type") == "success":
                        tp_broker_id = tp_response["result"].get("AppOrderID", "")
                        children.append(ChildOrderInfo(
                            kind="TP",
                            orderId=tp_order_id,
                            brokerOrderId=tp_broker_id,
                            status=OrderStatus.ACK
                        ))
                        
                        # Store TP order details
                        tp_details = OrderDetails(
                            orderId=tp_order_id,
                            brokerOrderId=tp_broker_id,
                            clientOrderId=f"{order_request.clientOrderId}_TP",
                            exchangeInstrumentID=order_request.exchangeInstrumentID,
                            side=OrderSide.BUY if order_request.side == OrderSide.SELL else OrderSide.SELL,
                            quantity=order_request.quantity,
                            filledQty=0,
                            status=OrderStatus.ACK,
                            orderType=order_request.tpOrderType or OrderType.LIMIT,
                            limitPrice=order_request.tpPrice,
                            stopPrice=None,
                            productType=order_request.productType,
                            timeInForce=order_request.timeInForce,
                            remarks=f"TP for {parent_order_id}",
                            children=[],
                            lastUpdate=datetime.now()
                        )
                        
                        async with self._lock:
                            self._orders[tp_order_id] = tp_details
                            self._broker_order_cache[tp_broker_id] = tp_order_id
                
                # Set up OCO relationship
                if order_request.oco and len(children) >= 2:
                    child_ids = [child.orderId for child in children]
                    async with self._lock:
                        self._oco_groups[parent_order_id] = child_ids
                
        except Exception as e:
            logger.error("Failed to place child orders", 
                        parent_order_id=parent_order_id,
                        error=str(e))
            
        return children
    
    def _build_xts_order_data(self, order_request: OrderRequest) -> Dict[str, Any]:
        return {
            "exchangeSegment": order_request.exchangeSegment,
            "exchangeInstrumentID": order_request.exchangeInstrumentID,
            "productType": order_request.productType.value,
            "orderType": order_request.orderType.value,
            "orderSide": order_request.side.value,
            "timeInForce": order_request.timeInForce.value,
            "disclosedQuantity": 0,
            "orderQuantity": order_request.quantity,
            "limitPrice": order_request.limitPrice or 0,
            "stopPrice": order_request.stopPrice or 0,
            "orderUniqueIdentifier": order_request.clientOrderId
        }
    
    def _build_sl_order_data(self, order_request: OrderRequest, parent_details: OrderDetails) -> Dict[str, Any]:
        return {
            "exchangeSegment": order_request.exchangeSegment,
            "exchangeInstrumentID": order_request.exchangeInstrumentID,
            "productType": order_request.productType.value,
            "orderType": order_request.slOrderType.value if order_request.slOrderType else "STOP",
            "orderSide": "BUY" if order_request.side == OrderSide.SELL else "SELL",
            "timeInForce": order_request.timeInForce.value,
            "disclosedQuantity": 0,
            "orderQuantity": order_request.quantity,
            "limitPrice": order_request.slLimitPrice or 0,
            "stopPrice": order_request.slTriggerPrice or 0,
            "orderUniqueIdentifier": f"{order_request.clientOrderId}_SL"
        }
    
    def _build_tp_order_data(self, order_request: OrderRequest, parent_details: OrderDetails) -> Dict[str, Any]:
        return {
            "exchangeSegment": order_request.exchangeSegment,
            "exchangeInstrumentID": order_request.exchangeInstrumentID,
            "productType": order_request.productType.value,
            "orderType": order_request.tpOrderType.value if order_request.tpOrderType else "LIMIT",
            "orderSide": "BUY" if order_request.side == OrderSide.SELL else "SELL",
            "timeInForce": order_request.timeInForce.value,
            "disclosedQuantity": 0,
            "orderQuantity": order_request.quantity,
            "limitPrice": order_request.tpPrice or 0,
            "stopPrice": 0,
            "orderUniqueIdentifier": f"{order_request.clientOrderId}_TP"
        }
    
    def _build_order_response(self, order_details: OrderDetails) -> OrderResponse:
        return OrderResponse(
            orderId=order_details.orderId,
            brokerOrderId=order_details.brokerOrderId,
            status=order_details.status,
            children=order_details.children
        )
    
    async def get_order(self, order_id: str) -> Optional[OrderDetails]:
        async with self._lock:
            return self._orders.get(order_id)
    
    async def get_all_orders(self) -> List[OrderDetails]:
        async with self._lock:
            return list(self._orders.values())
    
    async def cancel_order(self, order_id: str) -> bool:
        order = await self.get_order(order_id)
        if not order:
            return False
        
        try:
            async with XTSClient() as xts:
                response = await xts.cancel_order(order.brokerOrderId)
                
                if response.get("type") == "success":
                    async with self._lock:
                        order.status = OrderStatus.CANCELLED
                        order.lastUpdate = datetime.now()
                    return True
                    
        except Exception as e:
            logger.error("Order cancellation failed", order_id=order_id, error=str(e))
            
        return False
    
    async def handle_oco_fill(self, filled_order_id: str):
        """Handle OCO logic when a child order fills"""
        async with self._lock:
            for parent_id, child_ids in self._oco_groups.items():
                if filled_order_id in child_ids:
                    # Cancel the other child orders
                    for child_id in child_ids:
                        if child_id != filled_order_id:
                            asyncio.create_task(self.cancel_order(child_id))
                    
                    # Remove the OCO group
                    del self._oco_groups[parent_id]
                    break

order_manager = OrderManager()