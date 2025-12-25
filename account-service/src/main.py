"""
Account Service - Manages cloud accounts
"""

from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import setup_logging, get_logger
from app.middleware.correlation import CorrelationIdMiddleware
from app.middleware.error_handler import error_exception_handler
from app.routes import accounts, onboarding, inventory
from app.services.background_tasks import BackgroundTaskService

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifecycle manager"""
    print("=== STARTUP ===", flush=True)
    logger.info("Starting Account Service", extra={"event": "startup"})
    setup_logging(settings)
    logger.info("Logging configured")
    
    # Initialize database
    try:
        from app.core.database import init_db, close_db
        logger.info("Initializing database...")
        await init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {str(e)}", exc_info=True)
        # Continue anyway - database might already exist
    
    # Start background jobs
    try:
        await BackgroundTaskService.start_verification_timeout_job()
        logger.info("Background verification timeout job started")
    except Exception as e:
        logger.error(f"Failed to start background jobs: {str(e)}", exc_info=True)
    
    print("=== ROUTES REGISTERED ===", flush=True)
    print(f"Routes: {[str(r.path) for r in app.routes]}", flush=True)
    
    yield
    
    # Stop background jobs
    try:
        await BackgroundTaskService.stop_all_jobs()
        logger.info("Background jobs stopped")
    except Exception as e:
        logger.error(f"Error stopping background jobs: {str(e)}", exc_info=True)
    
    # Cleanup
    try:
        await close_db()
        logger.info("Database connection closed")
    except Exception as e:
        logger.error(f"Error closing database: {str(e)}", exc_info=True)
    
    logger.info("Shutting down Account Service", extra={"event": "shutdown"})


app = FastAPI(
    title="Cloud Account Service",
    description="Service for managing cloud accounts",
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

app.add_middleware(CorrelationIdMiddleware)

# Error handlers
app.add_exception_handler(Exception, error_exception_handler)

# Routes
try:
    # Legacy routes (deprecated but kept for backward compatibility)
    app.include_router(accounts.router)
    logger.info("Legacy account routes loaded")
    
    # New refactored routes (production ready)
    app.include_router(onboarding.router)
    logger.info("New onboarding routes loaded successfully")
    
    # Inventory routes (cloud resource discovery and management)
    app.include_router(inventory.router)
    logger.info("Inventory routes loaded successfully")
except Exception as e:
    logger.error(f"Failed to load routes: {str(e)}", exc_info=True)


@app.post("/api/v1/accounts/onboard/aws")
async def onboard_aws_account(
    account_name: str,
    account_identifier: str,
    contact_email: str,
    aws_account_number: str
):
    """Test endpoint"""
    from app.services.aws_service import AwsService
    import uuid
    
    aws = AwsService()
    external_id = str(uuid.uuid4())
    
    cf_template = aws.generate_cloudformation_template(
        external_id=external_id,
        role_name="OnboardingServiceRole"
    )
    
    return {
        "status": "pending",
        "account_id": str(uuid.uuid4()),
        "token": str(uuid.uuid4()),
        "cloudformation_template": cf_template[:100] + "...",
        "instructions": "Test"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy", "service": "account-service"}


@app.post("/api/v1/verification-timeout/check")
async def check_verification_timeouts():
    """
    Manually trigger verification timeout check (admin endpoint).
    
    Finds and marks stale onboarding requests as expired.
    """
    from app.services.verification_timeout_service import VerificationTimeoutService
    result = await VerificationTimeoutService.check_and_expire_stale_accounts()
    return result


@app.get("/api/v1/verification-timeout/status/{account_id}")
async def get_verification_timeout_status(account_id: int):
    """
    Get verification timeout status for an account.
    
    Shows days elapsed, days remaining, and expiration status.
    """
    from app.services.verification_timeout_service import VerificationTimeoutService
    status = await VerificationTimeoutService.get_timeout_status(account_id)
    if not status:
        return {"error": "Account not found or no verification initiated"}
    return status


@app.get("/api/v1/verification-timeout/pending")
async def get_pending_verification_accounts(days_threshold: int = None):
    """
    Get list of accounts pending verification.
    
    Optional: filter by days_threshold (only accounts initiated that many days ago or more).
    """
    from app.services.verification_timeout_service import VerificationTimeoutService
    accounts = await VerificationTimeoutService.get_pending_verification_accounts(days_threshold)
    return {
        "count": len(accounts),
        "accounts": [
            {
                "id": a.id,
                "account_name": a.account_name,
                "provider": a.provider.value,
                "status": a.onboarding_status.value,
                "initiated_at": a.onboarding_initiated_at.isoformat() if a.onboarding_initiated_at else None,
                "days_pending": (datetime.utcnow() - a.onboarding_initiated_at).days if a.onboarding_initiated_at else None
            }
            for a in accounts
        ]
    }


@app.get("/api/v1/background-jobs/status")
async def get_background_jobs_status():
    """Get status of all running background jobs"""
    jobs = BackgroundTaskService.get_running_tasks()
    return {
        "running_jobs": jobs,
        "total": len(jobs),
        "config": {
            "verification_timeout_enabled": settings.VERIFICATION_TIMEOUT_ENABLED,
            "verification_timeout_days": settings.VERIFICATION_TIMEOUT_DAYS,
            "background_job_interval_seconds": settings.BACKGROUND_JOB_INTERVAL_SECONDS,
            "max_verification_attempts": settings.MAX_VERIFICATION_ATTEMPTS
        }
    }


@app.get("/api/v1/verification-retry/status/{account_id}")
async def get_verification_retry_status(account_id: int):
    """
    Get verification retry status for an account.
    
    Shows current attempt count, max attempts, and remaining retries.
    """
    from app.services.verification_retry_service import VerificationRetryService
    status = await VerificationRetryService.get_retry_status(account_id)
    if not status:
        return {"error": "Account not found"}
    return status


@app.post("/api/v1/verification-retry/{account_id}/reset")
async def reset_verification_attempts(account_id: int):
    """
    Reset verification attempt count for manual retry (admin endpoint).
    
    Allows user to retry verification after failed attempts.
    """
    from app.services.verification_retry_service import VerificationRetryService
    success = await VerificationRetryService.reset_attempts(account_id)
    if success:
        return {"status": "success", "message": f"Reset verification attempts for account {account_id}"}
    return {"status": "error", "message": f"Account {account_id} not found"}


@app.get("/api/v1/verification-retry/failed-accounts")
async def get_accounts_failed_by_retries():
    """
    Get all accounts that failed due to exceeding max verification attempts.
    """
    from app.services.verification_retry_service import VerificationRetryService
    accounts = await VerificationRetryService.get_failed_by_retries()
    return {
        "count": len(accounts),
        "accounts": [
            {
                "id": a.id,
                "account_name": a.account_name,
                "provider": a.provider.value,
                "attempts": a.verification_attempt_count,
                "max_attempts": a.max_verification_attempts,
                "initiated_at": a.onboarding_initiated_at.isoformat() if a.onboarding_initiated_at else None
            }
            for a in accounts
        ]
    }


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "account-service",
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
