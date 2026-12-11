from slowapi import _rate_limit_exceeded_handler,Limiter
from slowapi.util import get_remote_address

from slowapi.errors import RateLimitExceeded
from core.config import get_config

from fastapi import FastAPI

settings = get_config()

limiter = Limiter(
    key_func=get_remote_address,
    key_prefix="datapilot",
    storage_uri=settings.redis_url,
    headers_enabled=True
)


