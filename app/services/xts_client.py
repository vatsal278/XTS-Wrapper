import httpx
import asyncio
import structlog
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
from app.core.config import get_settings
from app.models.common import ErrorResponse

logger = structlog.get_logger(__name__)
settings = get_settings()

class XTSClient:
    def __init__(self):
        self.base_url = settings.XTS_BASE_URL
        self.app_key = settings.XTS_APP_KEY
        self.app_secret = settings.XTS_APP_SECRET
        self.source = settings.XTS_SOURCE
        
        self.session_token: Optional[str] = None
        self.token_expires_at: Optional[datetime] = None
        self.interactive_url: Optional[str] = None  # Set by host lookup
        self.unique_key: Optional[str] = None  # Set by host lookup
        self.client = httpx.AsyncClient(timeout=30.0)
        
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    @property
    def is_session_valid(self) -> bool:
        if not self.session_token or not self.token_expires_at:
            return False
        return datetime.now() < self.token_expires_at - timedelta(minutes=5)
    
    @property
    def token_age_seconds(self) -> int:
        if not self.token_expires_at:
            return 0
        return max(0, int((self.token_expires_at - datetime.now()).total_seconds()))
    
    async def hostlookup_login(self) -> Dict[str, Any]:
        """Perform host lookup to get the interactive API endpoint"""
        hostlookup_payload = {
            "appKey": self.app_key,
            "secretKey": self.app_secret,
            "source": self.source,
            "accesspassword": "2021HostLookUpAccess",
            "version": "interactive_1.0.1"
        }
        
        try:
            response = await self.client.post(
                f"{self.base_url}/hostlookup",
                json=hostlookup_payload
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("type") == True:  # XTS returns boolean True, not string "success"
                    result = data["result"]
                    self.interactive_url = result.get("connectionString")
                    self.unique_key = result.get("uniqueKey")
                    logger.info("Host lookup successful", interactive_url=self.interactive_url)
                    return {
                        "status": "ok",
                        "interactiveURL": self.interactive_url,
                        "uniqueKey": self.unique_key
                    }
            
            logger.error("Host lookup failed", response=response.json())
            raise Exception(f"Host lookup failed: {response.json()}")
            
        except Exception as e:
            logger.error("Host lookup error", error=str(e))
            raise

    async def login(self, force_refresh: bool = False) -> Dict[str, Any]:
        if not force_refresh and self.is_session_valid:
            return {
                "status": "ok",
                "sessionToken": self.session_token,
                "expiresAt": self.token_expires_at.isoformat()
            }
        
        # Perform host lookup first if we don't have interactive URL
        if not self.interactive_url:
            await self.hostlookup_login()
        
        login_payload = {
            "appKey": self.app_key,
            "secretKey": self.app_secret,
            "source": self.source
        }
        
        # Add uniqueKey if we have it from host lookup
        if self.unique_key:
            login_payload["uniqueKey"] = self.unique_key
        
        try:
            # Use interactive URL from host lookup with correct endpoint
            login_url = f"{self.interactive_url}/user/session" if self.interactive_url else f"{self.base_url}/interactive/user/session"
            response = await self.client.post(
                login_url,
                json=login_payload
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("type") == "success":
                    self.session_token = data["result"]["token"]
                    self.token_expires_at = datetime.now() + timedelta(hours=8)
                    
                    logger.info("XTS session created successfully")
                    return {
                        "status": "ok",
                        "sessionToken": self.session_token,
                        "expiresAt": self.token_expires_at.isoformat()
                    }
            
            logger.error("XTS login failed", response=response.json())
            raise Exception(f"Login failed: {response.json()}")
            
        except Exception as e:
            logger.error("XTS login error", error=str(e))
            raise
    
    async def _make_authenticated_request(
        self, 
        method: str, 
        endpoint: str, 
        data: Optional[Dict] = None,
        retry_on_401: bool = True
    ) -> Dict[str, Any]:
        if not self.is_session_valid:
            await self.login()
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": self.session_token
        }
        
        try:
            response = await self.client.request(
                method,
                f"{self.base_url}{endpoint}",
                headers=headers,
                json=data
            )
            
            if response.status_code == 401 and retry_on_401:
                await self.login(force_refresh=True)
                headers["Authorization"] = self.session_token
                response = await self.client.request(
                    method,
                    f"{self.base_url}{endpoint}",
                    headers=headers,
                    json=data
                )
            
            return response.json()
            
        except Exception as e:
            logger.error("XTS API request failed", endpoint=endpoint, error=str(e))
            raise
    
    async def get_instruments(self, exchange_segment: str = "NSEFO") -> Dict[str, Any]:
        return await self._make_authenticated_request(
            "GET",
            f"/interactive/instruments/master?exchangeSegment={exchange_segment}"
        )
    
    async def place_order(self, order_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self._make_authenticated_request(
            "POST",
            "/interactive/orders",
            data=order_data
        )
    
    async def modify_order(self, app_order_id: str, modify_data: Dict[str, Any]) -> Dict[str, Any]:
        return await self._make_authenticated_request(
            "PUT",
            f"/interactive/orders/{app_order_id}",
            data=modify_data
        )
    
    async def cancel_order(self, app_order_id: str) -> Dict[str, Any]:
        return await self._make_authenticated_request(
            "DELETE",
            f"/interactive/orders/{app_order_id}"
        )
    
    async def get_orders(self) -> Dict[str, Any]:
        return await self._make_authenticated_request("GET", "/interactive/orders")
    
    async def get_trades(self) -> Dict[str, Any]:
        return await self._make_authenticated_request("GET", "/interactive/trades")
    
    async def get_positions(self) -> Dict[str, Any]:
        return await self._make_authenticated_request("GET", "/interactive/positions")
    
    async def get_balance(self) -> Dict[str, Any]:
        return await self._make_authenticated_request("GET", "/interactive/user/balance")