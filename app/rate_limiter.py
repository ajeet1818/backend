import redis
import time
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
import os
from app.models import TierEnum

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

class RateLimiterMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self.redis = redis.from_url(REDIS_URL)
        self.limits = {
            TierEnum.free: 10,  # requests per minute
            TierEnum.pro: 100,
            TierEnum.enterprise: 1000
        }

    def get_limit(self, tier: TierEnum):
        return self.limits[tier]

    async def dispatch(self, request: Request, call_next):
        # Assume tenant is in request.state from auth
        tenant = getattr(request.state, 'tenant', None)
        if not tenant:
            # If no tenant, perhaps skip or default
            return await call_next(request)
        
        limit = self.get_limit(tenant.tier)
        window_seconds = 60  # 1 minute
        client_key = f"rate_limit:{tenant.id}"
        
        current_time = int(time.time())
        window_start = current_time - window_seconds
        
        # Remove old requests outside the window
        self.redis.zremrangebyscore(client_key, 0, window_start)
        
        # Count requests in current window
        request_count = self.redis.zcard(client_key)
        
        if request_count >= limit:
            raise HTTPException(status_code=429, detail="Too many requests")
        
        # Add current request
        self.redis.zadd(client_key, {str(current_time): current_time})
        self.redis.expire(client_key, window_seconds)
        
        response = await call_next(request)
        return response