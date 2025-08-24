import asyncio
from typing import Dict, List, Optional
import structlog
from datetime import datetime
from app.services.xts_client import XTSClient
from app.models.instruments import InstrumentInfo

logger = structlog.get_logger(__name__)

class InstrumentCache:
    def __init__(self):
        self._instruments: Dict[str, Dict] = {}
        self._last_updated: Optional[datetime] = None
        self._lock = asyncio.Lock()
    
    async def get_instrument_by_details(
        self, 
        exchange_segment: str,
        symbol: str,
        expiry: str,
        strike: float,
        option_type: str
    ) -> Optional[InstrumentInfo]:
        await self._ensure_cache_loaded(exchange_segment)
        
        cache_key = f"{exchange_segment}_{symbol}_{expiry}_{strike}_{option_type}"
        instrument_data = self._instruments.get(cache_key)
        
        if instrument_data:
            return InstrumentInfo(
                exchangeInstrumentID=instrument_data["exchangeInstrumentID"],
                lotSize=instrument_data["lotSize"],
                strikeStep=instrument_data["strikeStep"],
                symbol=instrument_data["symbol"],
                expiry=instrument_data["expiry"],
                strike=instrument_data.get("strike"),
                optionType=instrument_data.get("optionType")
            )
        return None
    
    async def get_expiries_for_symbol(
        self,
        exchange_segment: str,
        symbol: str
    ) -> List[str]:
        await self._ensure_cache_loaded(exchange_segment)
        
        expiries = set()
        for key, instrument in self._instruments.items():
            if (instrument.get("exchangeSegment") == exchange_segment and 
                instrument.get("symbol") == symbol and
                instrument.get("expiry")):
                expiries.add(instrument["expiry"])
        
        return sorted(list(expiries))
    
    async def _ensure_cache_loaded(self, exchange_segment: str):
        async with self._lock:
            if self._should_refresh_cache():
                await self._load_instruments(exchange_segment)
    
    def _should_refresh_cache(self) -> bool:
        if not self._last_updated:
            return True
        
        hours_since_update = (datetime.now() - self._last_updated).total_seconds() / 3600
        return hours_since_update > 2
    
    async def _load_instruments(self, exchange_segment: str):
        try:
            async with XTSClient() as xts:
                response = await xts.get_instruments(exchange_segment)
                
                if response.get("type") == "success" and "result" in response:
                    instruments_data = response["result"]
                    
                    for instrument in instruments_data:
                        cache_key = self._build_cache_key(instrument)
                        
                        self._instruments[cache_key] = {
                            "exchangeInstrumentID": instrument.get("exchangeInstrumentID"),
                            "symbol": instrument.get("displayName", "").split()[0],
                            "expiry": self._parse_expiry(instrument.get("expiryDate", "")),
                            "strike": float(instrument.get("strikePrice", 0)),
                            "optionType": instrument.get("optionType"),
                            "lotSize": instrument.get("lotSize", 1),
                            "strikeStep": instrument.get("tickSize", 0.05),
                            "exchangeSegment": exchange_segment
                        }
                    
                    self._last_updated = datetime.now()
                    logger.info(f"Loaded {len(instruments_data)} instruments for {exchange_segment}")
                
        except Exception as e:
            logger.error("Failed to load instruments", error=str(e))
            raise
    
    def _build_cache_key(self, instrument: Dict) -> str:
        symbol = instrument.get("displayName", "").split()[0]
        expiry = self._parse_expiry(instrument.get("expiryDate", ""))
        strike = float(instrument.get("strikePrice", 0))
        option_type = instrument.get("optionType", "")
        exchange_segment = instrument.get("exchangeSegment", "NSEFO")
        
        return f"{exchange_segment}_{symbol}_{expiry}_{strike}_{option_type}"
    
    def _parse_expiry(self, expiry_date: str) -> str:
        if not expiry_date:
            return ""
        try:
            dt = datetime.strptime(expiry_date, "%Y-%m-%d %H:%M:%S")
            return dt.strftime("%Y-%m-%d")
        except:
            return expiry_date

instrument_cache = InstrumentCache()