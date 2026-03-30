# app/middleware/rate_limiter.py
from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from collections import defaultdict
from datetime import datetime, timedelta
import asyncio

class RateLimiter:
    """
    Simple in-memory rate limiter
    For production, use Redis for distributed rate limiting
    """
    def __init__(self):
        self.requests = defaultdict(list)
        self.cleanup_task = None
    
    def _cleanup_old_requests(self):
        """Remove requests older than 1 minute"""
        now = datetime.now()
        cutoff = now - timedelta(minutes=1)
        
        for ip in list(self.requests.keys()):
            self.requests[ip] = [
                req_time for req_time in self.requests[ip]
                if req_time > cutoff
            ]
            if not self.requests[ip]:
                del self.requests[ip]
    
    async def check_rate_limit(self, request: Request, max_requests: int = 10):
        """
        Check if request exceeds rate limit
        Default: 10 requests per minute per IP
        """
        client_ip = request.client.host
        now = datetime.now()
        
        # Cleanup old requests periodically
        self._cleanup_old_requests()
        
        # Get requests from this IP in last minute
        recent_requests = [
            req_time for req_time in self.requests[client_ip]
            if req_time > now - timedelta(minutes=1)
        ]
        
        if len(recent_requests) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Max {max_requests} requests per minute."
            )
        
        # Add current request
        self.requests[client_ip].append(now)

# Global rate limiter instance
rate_limiter = RateLimiter()
