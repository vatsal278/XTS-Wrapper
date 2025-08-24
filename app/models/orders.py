from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime
from enum import Enum

class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"

class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"

class TimeInForce(str, Enum):
    DAY = "DAY"
    IOC = "IOC"

class ProductType(str, Enum):
    NRML = "NRML"
    MIS = "MIS"
    CNC = "CNC"

class OrderStatus(str, Enum):
    PENDING = "PENDING"
    ACK = "ACK"
    PARTIAL = "PARTIAL"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"

class OptionType(str, Enum):
    CE = "CE"
    PE = "PE"

class OrderRequest(BaseModel):
    clientOrderId: str = Field(..., description="Unique client order ID for idempotency")
    exchangeSegment: str = Field(default="NSEFO")
    exchangeInstrumentID: int
    side: OrderSide
    quantity: int = Field(..., gt=0)
    orderType: OrderType
    limitPrice: Optional[float] = None
    stopPrice: Optional[float] = None
    timeInForce: TimeInForce = TimeInForce.DAY
    productType: ProductType = ProductType.NRML
    remarks: Optional[str] = None
    
    # SL/TP attachment
    attachSL: bool = False
    slOrderType: Optional[OrderType] = None
    slTriggerPrice: Optional[float] = None
    slLimitPrice: Optional[float] = None
    
    attachTP: bool = False
    tpOrderType: Optional[OrderType] = None
    tpPrice: Optional[float] = None
    
    oco: bool = False

class ChildOrderInfo(BaseModel):
    kind: Literal["SL", "TP"]
    orderId: str
    brokerOrderId: str
    status: OrderStatus

class OrderResponse(BaseModel):
    orderId: str
    brokerOrderId: str
    status: OrderStatus
    children: List[ChildOrderInfo] = []

class OrderDetails(BaseModel):
    orderId: str
    brokerOrderId: str
    clientOrderId: str
    exchangeInstrumentID: int
    side: OrderSide
    quantity: int
    filledQty: int = 0
    avgPrice: Optional[float] = None
    status: OrderStatus
    orderType: OrderType
    limitPrice: Optional[float] = None
    stopPrice: Optional[float] = None
    productType: ProductType
    timeInForce: TimeInForce
    remarks: Optional[str] = None
    children: List[ChildOrderInfo] = []
    lastUpdate: datetime

class OrderModifyRequest(BaseModel):
    limitPrice: Optional[float] = None
    quantity: Optional[int] = Field(None, gt=0)
    timeInForce: Optional[TimeInForce] = None

class StraddleLeg(OrderRequest):
    pass

class StraddleRequest(BaseModel):
    legs: List[StraddleLeg] = Field(..., min_items=2, max_items=2)
    atomic: bool = False

class TradeInfo(BaseModel):
    orderId: str
    brokerOrderId: str
    qty: int
    price: float
    ts: datetime