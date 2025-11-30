import time
from fastapi import HTTPException, status, Header
from collections import defaultdict, deque

class RateLimiter:
    def __init__(self, max_calls: int, time_window: int):
        self.max_calls = max_calls
        self.time_window = time_window  # in seconds
        # Dictionary to store request timestamps per tenant
        # Key: tenant_id, Value: deque of timestamps
        self.requests = defaultdict(deque)

    def __call__(self, x_tenant_id: str = Header(..., alias="x-tenant-id")):
        """
        This method allows the class instance to be used as a FastAPI dependency.
        """
        tenant_id = x_tenant_id
        now = time.time()
        tenant_history = self.requests[tenant_id]

        # Clean up old requests (older than the time window)
        while tenant_history and tenant_history[0] < now - self.time_window:
            tenant_history.popleft()

        # Check if limit is reached
        if len(tenant_history) >= self.max_calls:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Max {self.max_calls} requests per {self.time_window} seconds."
            )

        # Record the current request
        tenant_history.append(now)
        return True
