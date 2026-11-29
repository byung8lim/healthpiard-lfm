"""프로세스 내 토큰 버킷 형태의 단순 API 요청 제한."""
import time
from collections import defaultdict, deque
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, per_minute: int | None = None):
        super().__init__(app)
        try: self.limit = max(1, int(per_minute or __import__('os').environ.get("API_RATE_LIMIT_PER_MINUTE", "60")))
        except ValueError: self.limit = 60
        self.requests = defaultdict(deque)
    async def dispatch(self, request: Request, call_next):
        key = request.client.host if request.client else "unknown"; now = time.monotonic(); queue = self.requests[key]
        while queue and queue[0] <= now - 60: queue.popleft()
        if len(queue) >= self.limit: return JSONResponse({"detail": "rate limit exceeded"}, status_code=429)
        queue.append(now)
        return await call_next(request)
