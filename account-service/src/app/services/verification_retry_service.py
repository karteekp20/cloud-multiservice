"""Verification Retry Service - Handles verification attempt tracking and max retries"""

from datetime import datetime
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CloudAccount, OnboardingState
from app.core.logging import get_logger
from app.core.config import settings
from app.core.database import async_session

logger = get_logger(__name__)


class VerificationRetryService:
    """
    Service to handle verification attempts and retries.
    
    Tracks verification attempts and automatically marks accounts as failed
    after exceeding max retry limit.
    """
    
    @staticmethod
    async def increment_attempt(account_id: int) -> Tuple[int, int, bool]:
        """
        Increment verification attempt count for an account.
        
        Args:
            account_id: ID of account to increment
        
        Returns:
            Tuple of (current_attempt, max_attempts, is_exceeded)
        """
        try:
            async with async_session() as session:
                stmt = select(CloudAccount).where(CloudAccount.id == account_id)
                result = await session.execute(stmt)
                account = result.scalar_one_or_none()
                
                if not account:
                    logger.warning(f"Account {account_id} not found for retry increment")
                    return 0, 0, False
                
                # Increment attempt count
                account.verification_attempt_count += 1
                account.updated_at = datetime.utcnow()
                
                current_attempt = account.verification_attempt_count
                max_attempts = account.max_verification_attempts
                is_exceeded = current_attempt >= max_attempts
                
                # Mark as failed if exceeded max attempts
                if is_exceeded:
                    account.onboarding_status = OnboardingState.FAILED
                    logger.warning(
                        f"Account {account_id} exceeded max verification attempts ({current_attempt}/{max_attempts})",
                        extra={"account_id": account_id}
                    )
                
                session.add(account)
                await session.commit()
                
                logger.info(
                    f"Incremented verification attempt for account {account_id}",
                    extra={
                        "account_id": account_id,
                        "current_attempt": current_attempt,
                        "max_attempts": max_attempts,
                        "exceeded": is_exceeded
                    }
                )
                
                return current_attempt, max_attempts, is_exceeded
        
        except Exception as e:
            logger.error(
                f"Failed to increment verification attempt for account {account_id}: {str(e)}",
                exc_info=True
            )
            return 0, 0, False
    
    @staticmethod
    async def get_retry_status(account_id: int) -> Optional[dict]:
        """
        Get verification retry status for an account.
        
        Returns:
            dict with attempt count, max attempts, remaining retries, or None if not found
        """
        try:
            async with async_session() as session:
                stmt = select(CloudAccount).where(CloudAccount.id == account_id)
                result = await session.execute(stmt)
                account = result.scalar_one_or_none()
                
                if not account:
                    return None
                
                current_attempt = account.verification_attempt_count
                max_attempts = account.max_verification_attempts
                remaining = max(0, max_attempts - current_attempt)
                
                return {
                    "account_id": account_id,
                    "current_attempt": current_attempt,
                    "max_attempts": max_attempts,
                    "remaining_attempts": remaining,
                    "is_exceeded": current_attempt >= max_attempts,
                    "status": account.onboarding_status.value,
                    "initiated_at": account.onboarding_initiated_at.isoformat() if account.onboarding_initiated_at else None
                }
        
        except Exception as e:
            logger.error(
                f"Failed to get retry status for account {account_id}: {str(e)}",
                exc_info=True
            )
            return None
    
    @staticmethod
    async def reset_attempts(account_id: int) -> bool:
        """
        Reset verification attempt count (for manual retry).
        
        Args:
            account_id: ID of account to reset
        
        Returns:
            True if successful, False otherwise
        """
        try:
            async with async_session() as session:
                stmt = select(CloudAccount).where(CloudAccount.id == account_id)
                result = await session.execute(stmt)
                account = result.scalar_one_or_none()
                
                if not account:
                    return False
                
                account.verification_attempt_count = 0
                account.updated_at = datetime.utcnow()
                
                session.add(account)
                await session.commit()
                
                logger.info(
                    f"Reset verification attempts for account {account_id}",
                    extra={"account_id": account_id}
                )
                
                return True
        
        except Exception as e:
            logger.error(
                f"Failed to reset verification attempts for account {account_id}: {str(e)}",
                exc_info=True
            )
            return False
    
    @staticmethod
    async def get_failed_by_retries() -> list:
        """
        Get all accounts that failed due to exceeding max verification attempts.
        
        Returns:
            List of CloudAccount objects with failed status
        """
        try:
            async with async_session() as session:
                stmt = select(CloudAccount).where(
                    CloudAccount.onboarding_status == OnboardingState.FAILED
                )
                result = await session.execute(stmt)
                accounts = result.scalars().all()
                
                # Filter to only those that exceeded retry limit
                failed_by_retries = [
                    a for a in accounts
                    if a.verification_attempt_count >= a.max_verification_attempts
                ]
                
                return failed_by_retries
        
        except Exception as e:
            logger.error(
                f"Failed to get accounts failed by retries: {str(e)}",
                exc_info=True
            )
            return []
