from fastapi import FastAPI, Request
from contextlib import asynccontextmanager
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import logging
from registeration_service.core.setting import settings
from .api.endpoints import router
from .api.middleware import security_and_logging_middleware
from .services.verification_consumer import get_verification_consumer
from .core.exceptions import (
    ValidationError,
    RegisterationException,
    SecurityException,
    DatabaseError,
    RateLimitExceeded
)
from .core.logger import setup_logging
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Properly managed lifespan with error handling"""
    try:
        async with get_verification_consumer() as consumer:
            logging.info("Service started with active consumer")
            yield
    except Exception as e:
        logging.critical(f"Failed to start consumer: {str(e)}", exc_info=True)
        raise
# Initialize logging first
setup_logging()

app = FastAPI(
lifespan=lifespan
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"]
)
app.middleware("http")(security_and_logging_middleware)

# Routes
app.include_router(router)

@app.exception_handler(RegisterationException)
async def registration_exception_handler(request: Request, exc: RegisterationException):
    status_code = 500
    if isinstance(exc, (ValidationError, SecurityException)):
        status_code = 400
    elif isinstance(exc, DatabaseError):
        status_code = 503
    elif isinstance(exc, RateLimitExceeded):
        status_code = 429
    
    logging.error(f"Error processing request: {str(exc)}", 
        extra={
            "correlation_id": request.headers.get("X-Correlation-ID"),
            "user_id": getattr(request.state, 'user_id', None)
        }
    )
    
    return JSONResponse(
        status_code=status_code,
        content={
            "error": exc.__class__.__name__,
            "detail": str(exc),
            "correlation_id": request.headers.get("X-Correlation-ID")
        }
    )

# Debugging/production entry point
if __name__ == "__main__":
    # Debugger configuration (optional)
    if settings.DEBUG:
        import debugpy
        debugpy.listen(5678)
        debugpy.wait_for_client()  # Only pauses in debug mode
    
    # Start server with production/development settings
    import uvicorn
    uvicorn.run(
        "registeration_service.main:app",  # Changed to string for consistency
        host=settings.HOST,
        port=settings.PORT,
        log_level=settings.LOG_LEVEL.lower(),
        reload=settings.DEBUG
    )