from pydantic import BaseModel
from typing import List, Optional
from app.models.orders import OptionType

class InstrumentResolveRequest(BaseModel):
    exchangeSegment: str = "NSEFO"
    symbol: str
    expiry: str
    strike: float
    optionType: OptionType

class InstrumentInfo(BaseModel):
    exchangeInstrumentID: int
    lotSize: int
    strikeStep: float
    symbol: str
    expiry: str
    strike: Optional[float] = None
    optionType: Optional[OptionType] = None

class ExpiriesResponse(BaseModel):
    symbol: str
    expiries: List[str]