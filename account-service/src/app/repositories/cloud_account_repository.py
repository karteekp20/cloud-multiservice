"""Cloud Account Repository - Data Access Layer"""

from typing import List, Optional
from datetime import datetime, timedelta

from sqlalchemy import select, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CloudAccount, OnboardingState, CloudProvider
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class CloudAccountRepository:
    """Repository for CloudAccount CRUD operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, account: CloudAccount) -> CloudAccount:
        """Create new cloud account"""
        try:
            self.db.add(account)
            await self.db.commit()
            await self.db.refresh(account)
            logger.info(f"Created cloud account: {account.id}")
            return account
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to create account: {str(e)}", exc_info=True)
            raise
    
    async def get_by_id(self, account_id: int) -> Optional[CloudAccount]:
        """Get account by ID"""
        query = select(CloudAccount).where(CloudAccount.id == account_id)
        result = await self.db.execute(query)
        return result.scalars().first()
    
    async def get_by_external_id(
        self,
        provider: CloudProvider,
        external_account_id: str
    ) -> Optional[CloudAccount]:
        """Get account by provider and external account ID (unique constraint)"""
        query = select(CloudAccount).where(
            and_(
                CloudAccount.provider == provider,
                CloudAccount.external_account_id == external_account_id
            )
        )
        result = await self.db.execute(query)
        return result.scalars().first()
    
    async def get_by_onboarding_token(self, token: str) -> Optional[CloudAccount]:
        """Get account by onboarding token"""
        query = select(CloudAccount).where(CloudAccount.onboarding_token == token)
        result = await self.db.execute(query)
        return result.scalars().first()
    
    async def get_by_account_identifier(
        self,
        account_identifier: str
    ) -> Optional[CloudAccount]:
        """Get account by account identifier"""
        query = select(CloudAccount).where(
            CloudAccount.account_identifier == account_identifier
        )
        result = await self.db.execute(query)
        return result.scalars().first()
    
    async def list_all(
        self,
        skip: int = 0,
        limit: int = 10,
        provider: Optional[CloudProvider] = None,
        status: Optional[OnboardingState] = None,
        organization_id: Optional[str] = None,
        is_active: bool = True
    ) -> tuple[List[CloudAccount], int]:
        """List accounts with filters"""
        filters = [CloudAccount.is_active == is_active]
        
        if provider:
            filters.append(CloudAccount.provider == provider)
        if status:
            filters.append(CloudAccount.onboarding_status == status)
        if organization_id:
            filters.append(CloudAccount.organization_id == organization_id)
        
        # Get total count
        count_query = select(func.count(CloudAccount.id)).where(and_(*filters))
        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0
        
        # Get paginated results
        query = select(CloudAccount).where(and_(*filters)).offset(skip).limit(limit)
        result = await self.db.execute(query)
        accounts = result.scalars().all()
        
        return list(accounts), total
    
    async def list_by_organization(
        self,
        organization_id: str,
        skip: int = 0,
        limit: int = 10
    ) -> tuple[List[CloudAccount], int]:
        """List all accounts for an organization"""
        return await self.list_all(
            skip=skip,
            limit=limit,
            organization_id=organization_id
        )
    
    async def list_by_provider(
        self,
        provider: CloudProvider,
        skip: int = 0,
        limit: int = 10
    ) -> tuple[List[CloudAccount], int]:
        """List all accounts for a specific provider"""
        return await self.list_all(
            skip=skip,
            limit=limit,
            provider=provider
        )
    
    async def list_verified_accounts(
        self,
        skip: int = 0,
        limit: int = 10
    ) -> tuple[List[CloudAccount], int]:
        """List verified accounts"""
        return await self.list_all(
            skip=skip,
            limit=limit,
            status=OnboardingState.VERIFIED
        )
    
    async def update(self, account_id: int, **kwargs) -> Optional[CloudAccount]:
        """Update account fields"""
        try:
            query = select(CloudAccount).where(CloudAccount.id == account_id)
            result = await self.db.execute(query)
            account = result.scalars().first()
            
            if not account:
                return None
            
            # Update fields
            for key, value in kwargs.items():
                if hasattr(account, key):
                    setattr(account, key, value)
            
            account.updated_at = datetime.utcnow()
            
            self.db.add(account)
            await self.db.commit()
            await self.db.refresh(account)
            
            logger.info(f"Updated cloud account: {account_id}")
            return account
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to update account {account_id}: {str(e)}", exc_info=True)
            raise
    
    async def update_status(
        self,
        account_id: int,
        status: OnboardingState,
        message: str = ""
    ) -> Optional[CloudAccount]:
        """Update account onboarding status"""
        return await self.update(
            account_id,
            onboarding_status=status,
            updated_at=datetime.utcnow()
        )
    
    async def mark_verified(self, account_id: int) -> Optional[CloudAccount]:
        """Mark account as verified"""
        return await self.update(
            account_id,
            onboarding_status=OnboardingState.VERIFIED,
            verified_at=datetime.utcnow()
        )
    
    async def mark_revoked(self, account_id: int) -> Optional[CloudAccount]:
        """Mark account as revoked"""
        return await self.update(
            account_id,
            is_active=False,
            onboarding_status=OnboardingState.REVOKED,
            revoked_at=datetime.utcnow()
        )
    
    async def delete(self, account_id: int) -> bool:
        """Soft delete (set is_active to False)"""
        try:
            account = await self.get_by_id(account_id)
            if not account:
                return False
            
            account.is_active = False
            account.updated_at = datetime.utcnow()
            self.db.add(account)
            await self.db.commit()
            
            logger.info(f"Deleted cloud account: {account_id}")
            return True
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to delete account {account_id}: {str(e)}", exc_info=True)
            raise
    
    async def search(
        self,
        search_term: str,
        provider: Optional[CloudProvider] = None,
        skip: int = 0,
        limit: int = 10
    ) -> tuple[List[CloudAccount], int]:
        """Search accounts by name, email, or identifier"""
        filters = [
            CloudAccount.is_active == True,
            or_(
                CloudAccount.account_name.ilike(f"%{search_term}%"),
                CloudAccount.account_identifier.ilike(f"%{search_term}%"),
                CloudAccount.contact_email.ilike(f"%{search_term}%")
            )
        ]
        
        if provider:
            filters.append(CloudAccount.provider == provider)
        
        # Get total count
        count_query = select(func.count(CloudAccount.id)).where(and_(*filters))
        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0
        
        # Get paginated results
        query = select(CloudAccount).where(and_(*filters)).offset(skip).limit(limit)
        result = await self.db.execute(query)
        accounts = result.scalars().all()
        
        return list(accounts), total
    
    async def get_statistics(self, organization_id: Optional[str] = None) -> dict:
        """Get account statistics"""
        filters = [CloudAccount.is_active == True]
        if organization_id:
            filters.append(CloudAccount.organization_id == organization_id)
        
        # Query with aggregations
        base_query = select(CloudAccount).where(and_(*filters))
        
        # Count by provider
        provider_counts = {}
        for provider in CloudProvider:
            query = select(func.count(CloudAccount.id)).where(
                and_(
                    CloudAccount.provider == provider,
                    *filters
                )
            )
            result = await self.db.execute(query)
            provider_counts[provider.value] = result.scalar() or 0
        
        # Count by status
        status_counts = {}
        for status in OnboardingState:
            query = select(func.count(CloudAccount.id)).where(
                and_(
                    CloudAccount.onboarding_status == status,
                    *filters
                )
            )
            result = await self.db.execute(query)
            status_counts[status.value] = result.scalar() or 0
        
        # Total
        total_query = select(func.count(CloudAccount.id)).where(and_(*filters))
        total_result = await self.db.execute(total_query)
        total = total_result.scalar() or 0
        
        return {
            "total_accounts": total,
            "by_provider": provider_counts,
            "by_status": status_counts
        }
    
    async def get_stale_pending_verification_accounts(
        self,
        timeout_days: Optional[int] = None
    ) -> List[CloudAccount]:
        """
        Get accounts in pending verification state that have exceeded timeout.
        
        Args:
            timeout_days: Days to use for timeout check (defaults to VERIFICATION_TIMEOUT_DAYS config)
        
        Returns:
            List of stale accounts
        """
        timeout_days = timeout_days or settings.VERIFICATION_TIMEOUT_DAYS
        cutoff_time = datetime.now(UTC) - timedelta(days=timeout_days)
        
        query = select(CloudAccount).where(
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
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def mark_as_verification_expired(
        self,
        account_id: int
    ) -> Optional[CloudAccount]:
        """
        Mark account as failed due to verification timeout.
        
        Args:
            account_id: ID of account to mark
        
        Returns:
            Updated CloudAccount or None if not found
        """
        return await self.update(
            account_id,
            onboarding_status=OnboardingState.FAILED,
            verification_timeout_status="expired",
            updated_at=datetime.utcnow()
        )
    
    async def get_verification_pending_count(self) -> int:
        """Get count of accounts pending verification"""
        query = select(func.count(CloudAccount.id)).where(
            and_(
                CloudAccount.onboarding_status.in_([
                    OnboardingState.INITIATED,
                    OnboardingState.PENDING_VERIFICATION
                ]),
                CloudAccount.is_active == True
            )
        )
        result = await self.db.execute(query)
        return result.scalar() or 0
