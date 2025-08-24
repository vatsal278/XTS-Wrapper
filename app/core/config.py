from pydantic_settings import BaseSettings
from typing import Optional
from functools import lru_cache

class Settings(BaseSettings):
    XTS_BASE_URL: str = "https://developers.symphonyfintech.in"
    XTS_APP_KEY: str
    XTS_APP_SECRET: str
    XTS_SOURCE: str = "WEBAPI"
    
    INTERNAL_JWT_SECRET: str
    REDIS_URL: str = "redis://localhost:6379"
    
    RATE_LIMIT_PER_SECOND: int = 10
    MAX_RETRY_ATTEMPTS: int = 3
    RETRY_BACKOFF_SECONDS: float = 0.5
    
    LOG_LEVEL: str = "INFO"
    ADMIN_PAUSE_TRADING: bool = False
    
    class Config:
        env_file = ".env"

@lru_cache()
def get_settings():
    return Settings()