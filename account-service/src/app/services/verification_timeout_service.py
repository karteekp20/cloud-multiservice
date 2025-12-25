"""Verification Timeout Service - Handles automatic expiration of stale onboarding requests"""

from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CloudAccount, OnboardingState
from app.core.logging import get_logger
from app.core.config import settings
from app.core.database import async_session

logger = get_logger(__name__)


class VerificationTimeoutService:
    """
    Service to handle verification timeouts.
    
    Automatically marks accounts as expired if verification is not completed
    within the configured timeout period.
    """
    
    @staticmethod
    async def check_and_expire_stale_accounts() -> dict:
        """
        Check for stale onboarding requests and mark them as expired.
        
        Returns:
            dict: Statistics about expired accounts
        """
        if not settings.VERIFICATION_TIMEOUT_ENABLED:
            logger.info("Verification timeout check is disabled")
            return {"status": "disabled", "expired_count": 0}
        
        try:
            async with async_session() as session:
                # Calculate cutoff time
                timeout_delta = timedelta(days=settings.VERIFICATION_TIMEOUT_DAYS)
                cutoff_time = datetime.utcnow() - timeout_delta
                
                logger.info(
                    f"Starting verification timeout check (timeout: {settings.VERIFICATION_TIMEOUT_DAYS} days)",
                    extra={"cutoff_time": cutoff_time.isoformat()}
                )
                
                # Find accounts that are in initiated/pending_verification state
                # and were created before the cutoff time
                stmt = select(CloudAccount).where(
                    and_(
                        CloudAccount.onboarding_status.in_([
                            OnboardingState.INITIATED,
                            OnboardingState.PENDING_VERIFICATION
                        ]),
                        CloudAccount.onboarding_initiated_at.isnot(None),
                        CloudAccount.onboarding_initiated_at < cutoff_time,
                        CloudAccount.is_active == True
                    )
                )
                
                result = await session.execute(stmt)
                stale_accounts = result.scalars().all()
                
                if not stale_accounts:
                    logger.info("No stale accounts found for expiration")
                    return {
                        "status": "success",
                        "expired_count": 0,
                        "message": "No stale accounts to expire"
                    }
                
                logger.warning(
                    f"Found {len(stale_accounts)} stale accounts for expiration",
                    extra={"timeout_days": settings.VERIFICATION_TIMEOUT_DAYS}
                )
                
                # Mark them as expired/failed
                expired_count = 0
                for account in stale_accounts:
                    try:
                        account.onboarding_status = OnboardingState.FAILED
                        account.verification_timeout_status = "expired"
                        account.updated_at = datetime.utcnow()
                        
                        session.add(account)
                        expired_count += 1
                        
                        logger.info(
                            "Marked account as expired due to verification timeout",
                            extra={
                                "account_id": account.id,
                                "external_account_id": account.external_account_id,
                                "initiated_at": account.onboarding_initiated_at.isoformat(),
                                "days_elapsed": (datetime.now(UTC) - account.onboarding_initiated_at).days
                            }
                        )
                    except Exception as e:
                        logger.error(
                            f"Failed to mark account as expired: {str(e)}",
                            extra={"account_id": account.id},
                            exc_info=True
                        )
                
                # Commit all changes
                await session.commit()
                
                logger.info(
                    f"Successfully expired {expired_count} accounts",
                    extra={"expired_count": expired_count}
                )
                
                return {
                    "status": "success",
                    "expired_count": expired_count,
                    "message": f"Expired {expired_count} stale accounts"
                }
        
        except Exception as e:
            logger.error(
                f"Failed to check verification timeouts: {str(e)}",
                exc_info=True
            )
            return {
                "status": "error",
                "error": str(e),
                "expired_count": 0
            }
    
    @staticmethod
    async def get_pending_verification_accounts(
        days_threshold: Optional[int] = None
    ) -> List[CloudAccount]:
        """
        Get list of accounts pending verification.
        
        Args:
            days_threshold: Only return accounts initiated more than X days ago
        
        Returns:
            List of CloudAccount objects in pending verification state
        """
        try:
            async with async_session() as session:
                filters = [
                    CloudAccount.onboarding_status.in_([
                        OnboardingState.INITIATED,
                        OnboardingState.PENDING_VERIFICATION
                    ]),
                    CloudAccount.is_active == True
                ]
                
                if days_threshold:
                    cutoff_time = datetime.utcnow() - timedelta(days=days_threshold)
                    filters.append(CloudAccount.onboarding_initiated_at < cutoff_time)
                
                stmt = select(CloudAccount).where(and_(*filters))
                result = await session.execute(stmt)
                accounts = result.scalars().all()
                
                return list(accounts)
        
        except Exception as e:
            logger.error(
                f"Failed to get pending verification accounts: {str(e)}",
                exc_info=True
            )
            return []
    
    @staticmethod
    async def get_timeout_status(account_id: int) -> Optional[dict]:
        """
        Get verification timeout status for an account.
        
        Returns:
            dict with status, days_elapsed, days_remaining, or None if not found
        """
        try:
            async with async_session() as session:
                stmt = select(CloudAccount).where(CloudAccount.id == account_id)
                result = await session.execute(stmt)
                account = result.scalar_one_or_none()
                
                if not account or not account.onboarding_initiated_at:
                    return None
                
                elapsed = datetime.utcnow() - account.onboarding_initiated_at
                days_elapsed = elapsed.days
                days_remaining = settings.VERIFICATION_TIMEOUT_DAYS - days_elapsed
                
                return {
                    "account_id": account_id,
                    "status": account.onboarding_status.value,
                    "timeout_status": account.verification_timeout_status,
                    "initiated_at": account.onboarding_initiated_at.isoformat(),
                    "days_elapsed": days_elapsed,
                    "days_remaining": max(0, days_remaining),
                    "timeout_days": settings.VERIFICATION_TIMEOUT_DAYS,
                    "is_expired": days_remaining <= 0
                }
        
        except Exception as e:
            logger.error(
                f"Failed to get timeout status for account {account_id}: {str(e)}",
                exc_info=True
            )
            return None
