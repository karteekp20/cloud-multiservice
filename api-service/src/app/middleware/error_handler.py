"""Global error handler"""

from fastapi import Request
from fastapi.responses import JSONResponse
from app.core.logging import get_logger

logger = get_logger(__name__)


async def error_exception_handler(request: Request, exc: Exception):
    """Handle all exceptions"""
    correlation_id = getattr(request.state, "correlation_id", "unknown")
    
    logger.error(
        f"Unhandled exception: {str(exc)}",
        extra={"correlation_id": correlation_id, "error": str(exc)},
        exc_info=True,
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "correlation_id": correlation_id,
        },
    )
