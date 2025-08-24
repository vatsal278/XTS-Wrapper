from pydantic import BaseModel
from typing import Optional, List
from app.models.orders import ProductType, OptionType

class Position(BaseModel):
    exchangeInstrumentID: int
    symbol: str
    expiry: Optional[str] = None
    strike: Optional[float] = None
    optionType: Optional[OptionType] = None
    netQty: int
    avgPrice: float
    productType: ProductType
    pnl: float

class Margins(BaseModel):
    available: float
    utilized: float
    span: float = 0.0
    exposure: float = 0.0