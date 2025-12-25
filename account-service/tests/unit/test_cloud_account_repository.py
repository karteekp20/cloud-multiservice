"""Unit Tests for CloudAccount Repository"""

import pytest
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import (
    CloudAccount,
    CloudProvider,
    OnboardingState,
    SQLModel,
)
from app.repositories.cloud_account_repository import CloudAccountRepository


@pytest.fixture
async def test_db():
    """Create in-memory SQLite database for testing"""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        poolclass=StaticPool,
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with async_session() as session:
        yield session
    
    await engine.dispose()


@pytest.fixture
def sample_account():
    """Create sample cloud account"""
    return CloudAccount(
        account_name="Test AWS Account",
        account_identifier="test-aws-001",
        contact_email="test@example.com",
        provider=CloudProvider.AWS,
        external_account_id="123456789012",
        organization_id="org-123",
        organization_name="Test Org",
        onboarding_token="token-12345",
        external_id="external-id-123",
        provider_config={
            "region": "us-east-1",
            "cloudformation_template": "template-url"
        },
        role_arn="arn:aws:iam::123456789012:role/OnboardingServiceRole",
        tags={"env": "production", "team": "platform"}
    )


class TestCloudAccountRepository:
    """Tests for CloudAccount CRUD operations"""
    
    async def test_create_account(self, test_db, sample_account):
        """Test creating a new cloud account"""
        repo = CloudAccountRepository(test_db)
        
        created = await repo.create(sample_account)
        
        assert created.id is not None
        assert created.account_name == "Test AWS Account"
        assert created.provider == CloudProvider.AWS
        assert created.onboarding_status == OnboardingState.INITIATED
    
    async def test_get_account_by_id(self, test_db, sample_account):
        """Test retrieving account by ID"""
        repo = CloudAccountRepository(test_db)
        
        created = await repo.create(sample_account)
        retrieved = await repo.get_by_id(created.id)
        
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.account_name == "Test AWS Account"
    
    async def test_get_account_by_id_not_found(self, test_db):
        """Test retrieving non-existent account"""
        repo = CloudAccountRepository(test_db)
        
        result = await repo.get_by_id(99999)
        
        assert result is None
    
    async def test_get_by_external_id(self, test_db, sample_account):
        """Test getting account by external ID"""
        repo = CloudAccountRepository(test_db)
        
        created = await repo.create(sample_account)
        retrieved = await repo.get_by_external_id(
            CloudProvider.AWS,
            "123456789012"
        )
        
        assert retrieved is not None
        assert retrieved.id == created.id
    
    async def test_get_by_onboarding_token(self, test_db, sample_account):
        """Test getting account by onboarding token"""
        repo = CloudAccountRepository(test_db)
        
        created = await repo.create(sample_account)
        retrieved = await repo.get_by_onboarding_token("token-12345")
        
        assert retrieved is not None
        assert retrieved.id == created.id
    
    async def test_get_by_account_identifier(self, test_db, sample_account):
        """Test getting account by identifier"""
        repo = CloudAccountRepository(test_db)
        
        created = await repo.create(sample_account)
        retrieved = await repo.get_by_account_identifier("test-aws-001")
        
        assert retrieved is not None
        assert retrieved.id == created.id
    
    async def test_list_all_accounts(self, test_db):
        """Test listing all accounts"""
        repo = CloudAccountRepository(test_db)
        
        # Create multiple accounts
        for i in range(3):
            account = CloudAccount(
                account_name=f"Account {i}",
                account_identifier=f"id-{i}",
                contact_email=f"test{i}@example.com",
                provider=CloudProvider.AWS,
                external_account_id=f"account-{i}",
                onboarding_token=f"token-{i}"
            )
            await repo.create(account)
        
        accounts, total = await repo.list_all(skip=0, limit=10)
        
        assert len(accounts) == 3
        assert total == 3
    
    async def test_list_accounts_with_pagination(self, test_db):
        """Test list accounts with pagination"""
        repo = CloudAccountRepository(test_db)
        
        # Create 5 accounts
        for i in range(5):
            account = CloudAccount(
                account_name=f"Account {i}",
                account_identifier=f"id-{i}",
                contact_email=f"test{i}@example.com",
                provider=CloudProvider.AWS,
                external_account_id=f"account-{i}",
                onboarding_token=f"token-{i}"
            )
            await repo.create(account)
        
        # Page 1
        page1, total = await repo.list_all(skip=0, limit=2)
        assert len(page1) == 2
        assert total == 5
        
        # Page 2
        page2, _ = await repo.list_all(skip=2, limit=2)
        assert len(page2) == 2
        
        # Page 3
        page3, _ = await repo.list_all(skip=4, limit=2)
        assert len(page3) == 1
    
    async def test_list_by_provider(self, test_db):
        """Test filtering accounts by provider"""
        repo = CloudAccountRepository(test_db)
        
        # Create AWS account
        aws_account = CloudAccount(
            account_name="AWS Account",
            account_identifier="aws-1",
            contact_email="aws@example.com",
            provider=CloudProvider.AWS,
            external_account_id="aws-123",
            onboarding_token="token-aws"
        )
        await repo.create(aws_account)
        
        # Create Azure account
        azure_account = CloudAccount(
            account_name="Azure Account",
            account_identifier="azure-1",
            contact_email="azure@example.com",
            provider=CloudProvider.AZURE,
            external_account_id="azure-123",
            onboarding_token="token-azure"
        )
        await repo.create(azure_account)
        
        # List AWS accounts only
        aws_accounts, total = await repo.list_by_provider(CloudProvider.AWS)
        
        assert len(aws_accounts) == 1
        assert total == 1
        assert aws_accounts[0].provider == CloudProvider.AWS
    
    async def test_list_by_organization(self, test_db):
        """Test filtering accounts by organization"""
        repo = CloudAccountRepository(test_db)
        
        for i in range(2):
            account = CloudAccount(
                account_name=f"Account {i}",
                account_identifier=f"id-{i}",
                contact_email=f"test{i}@example.com",
                provider=CloudProvider.AWS,
                external_account_id=f"account-{i}",
                organization_id="org-123",
                onboarding_token=f"token-{i}"
            )
            await repo.create(account)
        
        accounts, total = await repo.list_by_organization("org-123")
        
        assert len(accounts) == 2
        assert total == 2
    
    async def test_list_verified_accounts(self, test_db):
        """Test filtering verified accounts"""
        repo = CloudAccountRepository(test_db)
        
        # Create verified account
        verified = CloudAccount(
            account_name="Verified Account",
            account_identifier="verified-1",
            contact_email="verified@example.com",
            provider=CloudProvider.AWS,
            external_account_id="verified-123",
            onboarding_status=OnboardingState.VERIFIED,
            onboarding_token="token-verified"
        )
        await repo.create(verified)
        
        # Create pending account
        pending = CloudAccount(
            account_name="Pending Account",
            account_identifier="pending-1",
            contact_email="pending@example.com",
            provider=CloudProvider.AWS,
            external_account_id="pending-123",
            onboarding_status=OnboardingState.INITIATED,
            onboarding_token="token-pending"
        )
        await repo.create(pending)
        
        verified_accounts, _ = await repo.list_verified_accounts()
        
        assert len(verified_accounts) == 1
        assert verified_accounts[0].onboarding_status == OnboardingState.VERIFIED
    
    async def test_update_account(self, test_db, sample_account):
        """Test updating account fields"""
        repo = CloudAccountRepository(test_db)
        
        created = await repo.create(sample_account)
        updated = await repo.update(
            created.id,
            account_name="Updated Account",
            contact_email="updated@example.com"
        )
        
        assert updated.account_name == "Updated Account"
        assert updated.contact_email == "updated@example.com"
        assert updated.updated_at > created.created_at
    
    async def test_update_status(self, test_db, sample_account):
        """Test updating account status"""
        repo = CloudAccountRepository(test_db)
        
        created = await repo.create(sample_account)
        updated = await repo.update_status(
            created.id,
            OnboardingState.VERIFIED
        )
        
        assert updated.onboarding_status == OnboardingState.VERIFIED
    
    async def test_mark_verified(self, test_db, sample_account):
        """Test marking account as verified"""
        repo = CloudAccountRepository(test_db)
        
        created = await repo.create(sample_account)
        verified = await repo.mark_verified(created.id)
        
        assert verified.onboarding_status == OnboardingState.VERIFIED
        assert verified.verified_at is not None
    
    async def test_mark_revoked(self, test_db, sample_account):
        """Test marking account as revoked"""
        repo = CloudAccountRepository(test_db)
        
        created = await repo.create(sample_account)
        revoked = await repo.mark_revoked(created.id)
        
        assert revoked.onboarding_status == OnboardingState.REVOKED
        assert revoked.is_active is False
        assert revoked.revoked_at is not None
    
    async def test_delete_account(self, test_db, sample_account):
        """Test soft deleting account"""
        repo = CloudAccountRepository(test_db)
        
        created = await repo.create(sample_account)
        deleted = await repo.delete(created.id)
        
        assert deleted is True
        
        # Verify soft delete
        retrieved = await repo.get_by_id(created.id)
        assert retrieved.is_active is False
    
    async def test_search_accounts(self, test_db):
        """Test searching accounts"""
        repo = CloudAccountRepository(test_db)
        
        account1 = CloudAccount(
            account_name="Production AWS",
            account_identifier="prod-aws-001",
            contact_email="prod@example.com",
            provider=CloudProvider.AWS,
            external_account_id="prod-123",
            onboarding_token="token-prod"
        )
        await repo.create(account1)
        
        account2 = CloudAccount(
            account_name="Development Azure",
            account_identifier="dev-azure-001",
            contact_email="dev@example.com",
            provider=CloudProvider.AZURE,
            external_account_id="dev-456",
            onboarding_token="token-dev"
        )
        await repo.create(account2)
        
        # Search by name
        results, total = await repo.search("Production")
        assert len(results) == 1
        assert results[0].account_name == "Production AWS"
        
        # Search by identifier
        results, total = await repo.search("dev-azure")
        assert len(results) == 1
        assert results[0].account_identifier == "dev-azure-001"
        
        # Search by email
        results, total = await repo.search("prod@example")
        assert len(results) == 1
    
    async def test_search_with_provider_filter(self, test_db):
        """Test searching with provider filter"""
        repo = CloudAccountRepository(test_db)
        
        # Create AWS account
        aws = CloudAccount(
            account_name="Test AWS",
            account_identifier="test-aws",
            contact_email="aws@test.com",
            provider=CloudProvider.AWS,
            external_account_id="aws-123",
            onboarding_token="token-aws"
        )
        await repo.create(aws)
        
        # Create Azure account
        azure = CloudAccount(
            account_name="Test Azure",
            account_identifier="test-azure",
            contact_email="azure@test.com",
            provider=CloudProvider.AZURE,
            external_account_id="azure-123",
            onboarding_token="token-azure"
        )
        await repo.create(azure)
        
        # Search for "Test" in AWS only
        results, _ = await repo.search("Test", provider=CloudProvider.AWS)
        assert len(results) == 1
        assert results[0].provider == CloudProvider.AWS
    
    async def test_get_statistics(self, test_db):
        """Test getting account statistics"""
        repo = CloudAccountRepository(test_db)
        
        # Create various accounts
        aws_verified = CloudAccount(
            account_name="AWS Verified",
            account_identifier="aws-v",
            contact_email="aws@test.com",
            provider=CloudProvider.AWS,
            external_account_id="aws-v-123",
            onboarding_status=OnboardingState.VERIFIED,
            onboarding_token="token-aws-v"
        )
        await repo.create(aws_verified)
        
        aws_pending = CloudAccount(
            account_name="AWS Pending",
            account_identifier="aws-p",
            contact_email="aws2@test.com",
            provider=CloudProvider.AWS,
            external_account_id="aws-p-123",
            onboarding_status=OnboardingState.INITIATED,
            onboarding_token="token-aws-p"
        )
        await repo.create(aws_pending)
        
        azure = CloudAccount(
            account_name="Azure Test",
            account_identifier="azure-t",
            contact_email="azure@test.com",
            provider=CloudProvider.AZURE,
            external_account_id="azure-123",
            onboarding_status=OnboardingState.VERIFIED,
            onboarding_token="token-azure"
        )
        await repo.create(azure)
        
        stats = await repo.get_statistics()
        
        assert stats["total_accounts"] == 3
        assert stats["by_provider"]["aws"] == 2
        assert stats["by_provider"]["azure"] == 1
        assert stats["by_status"]["verified"] == 2
        assert stats["by_status"]["initiated"] == 1
    
    async def test_get_statistics_by_organization(self, test_db):
        """Test getting statistics for specific organization"""
        repo = CloudAccountRepository(test_db)
        
        # Create accounts in org1
        for i in range(2):
            account = CloudAccount(
                account_name=f"Org1 Account {i}",
                account_identifier=f"org1-{i}",
                contact_email=f"org1-{i}@test.com",
                provider=CloudProvider.AWS,
                external_account_id=f"org1-{i}-123",
                organization_id="org-1",
                onboarding_token=f"token-org1-{i}"
            )
            await repo.create(account)
        
        # Create account in org2
        account = CloudAccount(
            account_name="Org2 Account",
            account_identifier="org2-1",
            contact_email="org2@test.com",
            provider=CloudProvider.AWS,
            external_account_id="org2-1-123",
            organization_id="org-2",
            onboarding_token="token-org2"
        )
        await repo.create(account)
        
        # Get stats for org-1
        stats = await repo.get_statistics(organization_id="org-1")
        
        assert stats["total_accounts"] == 2
