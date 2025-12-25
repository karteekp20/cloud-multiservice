"""Background Task Service - Periodic jobs for verification timeout and cleanup"""

import asyncio
from datetime import datetime

from app.core.logging import get_logger
from app.core.config import settings
from app.services.verification_timeout_service import VerificationTimeoutService

logger = get_logger(__name__)


class BackgroundTaskService:
    """Service to manage background tasks and scheduled jobs"""
    
    _running_tasks = {}
    
    @classmethod
    async def start_verification_timeout_job(cls):
        """
        Start the verification timeout background job.
        
        Periodically checks for stale onboarding requests and marks them as expired.
        """
        if not settings.VERIFICATION_TIMEOUT_ENABLED:
            logger.info("Verification timeout job is disabled")
            return
        
        job_name = "verification_timeout_job"
        
        if job_name in cls._running_tasks:
            logger.warning(f"{job_name} is already running")
            return
        
        logger.info(
            f"Starting {job_name}",
            extra={
                "interval_seconds": settings.BACKGROUND_JOB_INTERVAL_SECONDS,
                "timeout_days": settings.VERIFICATION_TIMEOUT_DAYS
            }
        )
        
        task = asyncio.create_task(
            cls._run_verification_timeout_job()
        )
        cls._running_tasks[job_name] = task
    
    @classmethod
    async def _run_verification_timeout_job(cls):
        """
        Main loop for verification timeout job.
        
        Runs periodically to check and expire stale accounts.
        """
        job_name = "verification_timeout_job"
        interval = settings.BACKGROUND_JOB_INTERVAL_SECONDS
        
        try:
            while True:
                try:
                    logger.debug(
                        f"Running {job_name}",
                        extra={"timestamp": datetime.utcnow().isoformat()}
                    )
                    
                    result = await VerificationTimeoutService.check_and_expire_stale_accounts()
                    
                    logger.info(
                        f"{job_name} completed",
                        extra={
                            "result": result,
                            "next_run_seconds": interval
                        }
                    )
                
                except Exception as e:
                    logger.error(
                        f"{job_name} encountered an error: {str(e)}",
                        exc_info=True,
                        extra={"next_retry_seconds": interval}
                    )
                
                # Wait for the next interval
                await asyncio.sleep(interval)
        
        except asyncio.CancelledError:
            logger.info(f"{job_name} has been cancelled")
            if job_name in cls._running_tasks:
                del cls._running_tasks[job_name]
        except Exception as e:
            logger.error(
                f"{job_name} unexpected error: {str(e)}",
                exc_info=True
            )
            if job_name in cls._running_tasks:
                del cls._running_tasks[job_name]
    
    @classmethod
    async def stop_verification_timeout_job(cls):
        """Stop the verification timeout background job"""
        job_name = "verification_timeout_job"
        
        if job_name in cls._running_tasks:
            task = cls._running_tasks[job_name]
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            logger.info(f"{job_name} has been stopped")
    
    @classmethod
    async def stop_all_jobs(cls):
        """Stop all background jobs"""
        logger.info("Stopping all background jobs")
        
        for job_name, task in list(cls._running_tasks.items()):
            try:
                task.cancel()
                await task
            except asyncio.CancelledError:
                pass
            except Exception as e:
                logger.error(
                    f"Error stopping {job_name}: {str(e)}",
                    exc_info=True
                )
        
        cls._running_tasks.clear()
        logger.info("All background jobs stopped")
    
    @classmethod
    def get_running_tasks(cls) -> dict:
        """Get list of currently running background tasks"""
        return {
            name: {
                "name": name,
                "running": not task.done(),
                "cancelled": task.cancelled()
            }
            for name, task in cls._running_tasks.items()
        }
