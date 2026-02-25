from fastapi import Request
from fastapi.responses import JSONResponse
import time
import logging
import secrets
from typing import Callable, Awaitable
from ..core.setting import settings
from ..core.exceptions import SecurityException
from ..utils.redis_client import get_redis

logger = logging.getLogger(__name__)

async def security_and_logging_middleware(
    request: Request, 
    call_next: Callable[[Request], Awaitable]
):
    """Combined security checks and request logging middleware"""
    start_time = time.time()
    process_id = secrets.token_hex(8)
    redis_gen = get_redis()
    redis = await redis_gen.__anext__()

    try:
        # Get client IP considering proxies
        client_ip = request.headers.get("X-Forwarded-For", request.client.host.split(":")[0])

        # ===== Security Checks =====
        # Host validation
        if settings.ALLOWED_HOSTS and client_ip not in settings.ALLOWED_HOSTS:
            logger.warning(f"Blocked request from unauthorized host: {client_ip}")
            raise SecurityException(f"Requests from {client_ip} are not allowed")

        # Rate limiting
        if settings.RATE_LIMIT_ENABLED:
            rate_limit_key = f"rate_limit:{client_ip}:{request.url.path}"
            current_count = await redis.get(rate_limit_key) or 0
            
            if int(current_count) >= settings.RATE_LIMIT_REQUESTS_PER_MINUTE:
                logger.warning(f"Rate limit exceeded for {client_ip}")
                raise SecurityException("Too many requests - try again later")

            # Atomic increment and set expiration
            await redis.incr(rate_limit_key)
            if int(current_count) == 0:
                await redis.expire(rate_limit_key, 60)

        # ===== Request Logging =====
        logger.info(
            f"Incoming request | ID: {process_id} | "
            f"IP: {client_ip} | "
            f"Path: {request.url.path} | "
            f"Method: {request.method}"
        )
        logger.debug(f"Request headers: {dict(request.headers)}")
        logger.debug(f"Query params: {dict(request.query_params)}")

        # Process request
        response = await call_next(request)

    except SecurityException as e:
        return JSONResponse(
            status_code=403,
            content={
                "error": "Security violation",
                "detail": str(e),
                "request_id": process_id
            },
            headers={
                "X-Request-ID": process_id,
                "X-Error-Type": "security_violation"
            }
        )
    
    except Exception as e:
        logger.error(
            f"Request processing failed | ID: {process_id} | "
            f"Error: {str(e)}", 
            exc_info=True
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal server error",
                "request_id": process_id
            },
            headers={"X-Request-ID": process_id}
        )

    # ===== Response Logging =====
    process_time = time.time() - start_time
    response.headers.update({
        "X-Process-Time": f"{process_time:.3f}s",
        "X-Request-ID": process_id,
        "Access-Control-Allow-Origin": ",".join(settings.CORS_ALLOWED_ORIGINS),
        "Access-Control-Allow-Methods": "POST, GET, OPTIONS"
    })

    logger.info(
        f"Request completed | ID: {process_id} | "
        f"Status: {response.status_code} | "
        f"Duration: {process_time:.3f}s"
    )

    return response