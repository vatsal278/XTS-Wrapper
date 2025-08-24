from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from typing import Optional
from app.core.config import get_settings

settings = get_settings()
security = HTTPBearer()

async def verify_internal_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    import logging
    logger = logging.getLogger(__name__)
    
    if not credentials:
        logger.error("No credentials provided")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    try:
        token = credentials.credentials
        logger.info(f"Token received (first 20 chars): {token[:20]}...")
        logger.info(f"JWT Secret (first 10 chars): {settings.INTERNAL_JWT_SECRET[:10]}...")
        
        payload = jwt.decode(token, settings.INTERNAL_JWT_SECRET, algorithms=["HS256"])
        logger.info(f"Token decoded successfully: {payload}")
        return payload
        
    except JWTError as e:
        logger.error(f"JWT decode error: {str(e)}")
        logger.error(f"Token: {token}")
        logger.error(f"Secret: {settings.INTERNAL_JWT_SECRET}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )