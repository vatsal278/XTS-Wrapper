from pydantic import BaseModel
from typing import Optional

class ErrorResponse(BaseModel):
    error: str
    message: str
    brokerCode: Optional[str] = None
    orderId: Optional[str] = None

class SuccessResponse(BaseModel):
    status: str = "ok"
    message: Optional[str] = None

class HealthResponse(BaseModel):
    ok: bool = True

class ReadyResponse(BaseModel):
    connected: bool
    tokenAgeSec: int
    ws: dict = {"orders": True}

class SessionResponse(BaseModel):
    status: str = "ok"
    sessionToken: str
    expiresAt: str

class SessionRequest(BaseModel):
    forceRefresh: bool = False