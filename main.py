from fastapi import FastAPI, HTTPException, Depends, Header, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn
import logging
from typing import Optional

from app.core.config import get_settings
from app.api.routes import session, instruments, orders, positions, admin, health
from app.services.xts_client import XTSClient
from app.services.websocket_manager import ConnectionManager
from app.core.auth import verify_internal_token

settings = get_settings()
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting XTS Wrapper API")
    yield
    logger.info("Shutting down XTS Wrapper API")

app = FastAPI(
    title="XTS Trading API Wrapper",
    description="Clean API wrapper for XTS trading platform with OCO support",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(session.router, prefix="/xts/session", tags=["Session"])
app.include_router(instruments.router, prefix="/xts/instruments", tags=["Instruments"])
app.include_router(orders.router, prefix="/xts/orders", tags=["Orders"])
app.include_router(positions.router, prefix="/xts/positions", tags=["Positions"])
app.include_router(admin.router, prefix="/xts/admin", tags=["Admin"])
app.include_router(health.router, prefix="/xts", tags=["Health"])

manager = ConnectionManager()

@app.get("/")
async def root():
    return {
        "service": "XTS Trading API Wrapper",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/xts/health",
        "status": "running"
    }

@app.get("/test-auth")
async def test_auth():
    return {"message": "This endpoint works without authentication!"}

@app.get("/test-auth-required")
async def test_auth_required(_: dict = Depends(verify_internal_token)):
    return {"message": "Authentication successful!", "user": "test-client"}

@app.websocket("/xts/ws/orders")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            _ = await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )