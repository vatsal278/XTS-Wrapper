import asyncio
import time
from typing import Optional
from app.core.config import get_settings

settings = get_settings()

class RateLimiter:
    def __init__(self, max_calls_per_second: int = settings.RATE_LIMIT_PER_SECOND):
        self.max_calls_per_second = max_calls_per_second
        self.calls = []
        self.lock = asyncio.Lock()
    
    async def acquire(self):
        """Acquire a rate limit token. Blocks if rate limit would be exceeded."""
        async with self.lock:
            now = time.time()
            
            # Remove calls older than 1 second
            self.calls = [call_time for call_time in self.calls if now - call_time < 1.0]
            
            # If we're at the limit, wait
            if len(self.calls) >= self.max_calls_per_second:
                wait_time = 1.0 - (now - self.calls[0])
                if wait_time > 0:
                    await asyncio.sleep(wait_time)
                    return await self.acquire()  # Recursive call after waiting
            
            # Record this call
            self.calls.append(now)

rate_limiter = RateLimiter()