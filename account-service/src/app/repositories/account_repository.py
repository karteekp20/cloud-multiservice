"""Account Repository - Data Access Layer"""

from sqlmodel import Session, select
from typing import Optional, List
import uuid
from app.models import CloudAccount, OnboardingToken, DiscoveredResource, CloudProviderEnum
from app.core.logging import get_logger
from datetime import datetime, UTC

logger = get_logger(__name__)


class AccountRepository:
    """Data access for cloud accounts"""
    
    def __init__(self, session: Session):
        self.session = session
    
    async def create_account(
        self,
        provider: CloudProviderEnum,
        name: str,
        account_identifier: str,
        contact_email: str,
        **kwargs
    ) -> CloudAccount:
        """Create a new cloud account"""
        
        account_id = str(uuid.uuid4())
        
        account = CloudAccount(
            id=account_id,
            provider=provider,
            name=name,
            account_identifier=account_identifier,
            contact_email=contact_email,
            **kwargs
        )
        
        self.session.add(account)
        await self.session.commit()
        await self.session.refresh(account)
        
        logger.info(
            f"Created cloud account",
            extra={
                "account_id": account_id,
                "provider": provider,
                "name": name
            }
        )
        
        return account
    
    async def get_account(self, account_id: str) -> Optional[CloudAccount]:
        """Get account by ID"""
        statement = select(CloudAccount).where(CloudAccount.id == account_id)
        return await self.session.exec(statement)
    
    async def get_accounts_by_provider(
        self,
        provider: CloudProviderEnum,
        is_active: bool = True
    ) -> List[CloudAccount]:
        """Get accounts by provider"""
        statement = select(CloudAccount).where(
            CloudAccount.provider == provider,
            CloudAccount.is_active == is_active
        )
        return await self.session.exec(statement)
    
    async def list_accounts(
        self,
        skip: int = 0,
        limit: int = 100,
        is_active: bool = True
    ) -> tuple[List[CloudAccount], int]:
        """List accounts with pagination"""
        
        statement = select(CloudAccount).where(
            CloudAccount.is_active == is_active
        ).offset(skip).limit(limit)
        
        accounts = await self.session.exec(statement)
        
        count_statement = select(CloudAccount).where(
            CloudAccount.is_active == is_active
        )
        total = len(await self.session.exec(count_statement))
        
        return accounts, total
    
    async def update_account(
        self,
        account_id: str,
        **kwargs
    ) -> Optional[CloudAccount]:
        """Update account"""
        
        account = await self.get_account(account_id)
        if not account:
            return None
        
        # Update fields
        for key, value in kwargs.items():
            if hasattr(account, key) and value is not None:
                setattr(account, key, value)
        
        account.updated_at = datetime.now(UTC)
        self.session.add(account)
        await self.session.commit()
        await self.session.refresh(account)
        
        logger.info(
            f"Updated account",
            extra={"account_id": account_id, "fields": list(kwargs.keys())}
        )
        
        return account
    
    async def deactivate_account(self, account_id: str) -> bool:
        """Deactivate account"""
        account = await self.update_account(account_id, is_active=False)
        return account is not None
    
    # ==================== Onboarding Tokens ====================
    
    async def create_onboarding_token(
        self,
        account_id: str,
        provider: CloudProviderEnum,
        onboarding_url: str,
        expires_at: datetime
    ) -> OnboardingToken:
        """Create onboarding token"""
        
        token_id = str(uuid.uuid4())
        token_value = str(uuid.uuid4())
        
        token = OnboardingToken(
            id=token_id,
            account_id=account_id,
            token=token_value,
            provider=provider,
            onboarding_url=onboarding_url,
            expires_at=expires_at
        )
        
        self.session.add(token)
        await self.session.commit()
        await self.session.refresh(token)
        
        logger.info(
            f"Created onboarding token",
            extra={"account_id": account_id, "provider": provider}
        )
        
        return token
    
    async def get_onboarding_token(self, token: str) -> Optional[OnboardingToken]:
        """Get onboarding token"""
        statement = select(OnboardingToken).where(OnboardingToken.token == token)
        return await self.session.exec(statement)
    
    async def mark_token_completed(self, token_id: str) -> Optional[OnboardingToken]:
        """Mark token as completed"""
        statement = select(OnboardingToken).where(OnboardingToken.id == token_id)
        token = await self.session.exec(statement)
        
        if token:
            token.status = "completed"
            token.completed_at = datetime.now(UTC)
            self.session.add(token)
            await self.session.commit()
            
        return token
    
    # ==================== Discovered Resources ====================
    
    async def create_discovered_resources(
        self,
        account_id: str,
        resources: dict
    ) -> List[DiscoveredResource]:
        """Save discovered resources"""
        
        created_resources = []
        
        # EC2 instances
        for instance in resources.get('ec2_instances', []):
            resource = DiscoveredResource(
                id=str(uuid.uuid4()),
                account_id=account_id,
                resource_type='ec2_instance',
                resource_id=instance['instance_id'],
                resource_name=instance.get('instance_id'),
                provider='aws',
                region=instance.get('region'),
                metadata=instance
            )
            self.session.add(resource)
            created_resources.append(resource)
        
        # S3 buckets
        for bucket in resources.get('s3_buckets', []):
            resource = DiscoveredResource(
                id=str(uuid.uuid4()),
                account_id=account_id,
                resource_type='s3_bucket',
                resource_id=bucket['name'],
                resource_name=bucket['name'],
                provider='aws',
                region='global',
                metadata=bucket
            )
            self.session.add(resource)
            created_resources.append(resource)
        
        # RDS databases
        for db in resources.get('rds_databases', []):
            resource = DiscoveredResource(
                id=str(uuid.uuid4()),
                account_id=account_id,
                resource_type='rds_database',
                resource_id=db['db_instance_identifier'],
                resource_name=db['db_instance_identifier'],
                provider='aws',
                metadata=db
            )
            self.session.add(resource)
            created_resources.append(resource)
        
        # VPCs
        for vpc in resources.get('vpcs', []):
            resource = DiscoveredResource(
                id=str(uuid.uuid4()),
                account_id=account_id,
                resource_type='vpc',
                resource_id=vpc['vpc_id'],
                resource_name=vpc['vpc_id'],
                provider='aws',
                metadata=vpc
            )
            self.session.add(resource)
            created_resources.append(resource)
        
        await self.session.commit()
        
        logger.info(
            f"Saved {len(created_resources)} discovered resources",
            extra={
                "account_id": account_id,
                "total": len(created_resources)
            }
        )
        
        return created_resources
    
    async def get_discovered_resources(
        self,
        account_id: str,
        resource_type: Optional[str] = None
    ) -> List[DiscoveredResource]:
        """Get discovered resources"""
        
        statement = select(DiscoveredResource).where(
            DiscoveredResource.account_id == account_id
        )
        
        if resource_type:
            statement = statement.where(
                DiscoveredResource.resource_type == resource_type
            )
        
        return await self.session.exec(statement)
