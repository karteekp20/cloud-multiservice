"""
API Gateway Service - FastAPI Entry Point
Routes requests to appropriate services
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app.core.config import settings
from app.core.logging import setup_logging, get_logger
from app.middleware.correlation import CorrelationIdMiddleware
from app.middleware.error_handler import error_exception_handler

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifecycle manager"""
    logger.info("Starting API Gateway Service", extra={"event": "startup"})
    setup_logging(settings)
    logger.info("Logging configured")
    
    yield
    
    logger.info("Shutting down API Gateway Service", extra={"event": "shutdown"})


app = FastAPI(
    title="Cloud Account API Gateway",
    description="API Gateway for Cloud Account Services",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS,
)

app.add_middleware(CorrelationIdMiddleware)

# Error handlers
app.add_exception_handler(Exception, error_exception_handler)


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy", "service": "api-gateway"}


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "api-gateway",
        "version": "0.1.0",
        "status": "running",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=settings.SERVER_PORT,
        workers=settings.SERVER_WORKERS,
        log_config=None,
    )
