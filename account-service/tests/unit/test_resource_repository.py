"""Unit Tests for Resource Repository"""

import pytest
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.models import (
    CloudAccount,
    DiscoveredResource,
    CloudProvider,
    ResourceType,
    OnboardingState,
    SQLModel,
)
from app.repositories.resource_repository import ResourceRepository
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
async def test_account(test_db):
    """Create test cloud account"""
    account = CloudAccount(
        account_name="Test Account",
        account_identifier="test-1",
        contact_email="test@example.com",
        provider=CloudProvider.AWS,
        external_account_id="123456789012",
        onboarding_token="token-123",
        onboarding_status=OnboardingState.VERIFIED
    )
    repo = CloudAccountRepository(test_db)
    return await repo.create(account)


@pytest.fixture
def sample_resource(test_account):
    """Create sample discovered resource"""
    return DiscoveredResource(
        cloud_account_id=test_account.id,
        provider=CloudProvider.AWS,
        resource_type=ResourceType.EC2_INSTANCE,
        provider_resource_id="i-0123456789abcdef0",
        resource_name="web-server-01",
        region="us-east-1",
        availability_zone="us-east-1a",
        state="running",
        is_running=True,
        resource_metadata={
            "instance_type": "t3.medium",
            "launch_time": "2024-01-01T00:00:00Z",
            "vpc_id": "vpc-123456"
        },
        estimated_monthly_cost=15.50,
        tags={"environment": "production", "team": "backend"}
    )


class TestResourceRepository:
    """Tests for DiscoveredResource CRUD operations"""
    
    async def test_create_resource(self, test_db, test_account, sample_resource):
        """Test creating a discovered resource"""
        repo = ResourceRepository(test_db)
        
        created = await repo.create(sample_resource)
        
        assert created.id is not None
        assert created.cloud_account_id == test_account.id
        assert created.resource_name == "web-server-01"
        assert created.is_running is True
    
    async def test_get_resource_by_id(self, test_db, sample_resource):
        """Test retrieving resource by ID"""
        repo = ResourceRepository(test_db)
        
        created = await repo.create(sample_resource)
        retrieved = await repo.get_by_id(created.id)
        
        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.resource_name == "web-server-01"
    
    async def test_get_by_provider_id(self, test_db, test_account, sample_resource):
        """Test getting resource by provider's resource ID"""
        repo = ResourceRepository(test_db)
        
        created = await repo.create(sample_resource)
        retrieved = await repo.get_by_provider_id(
            test_account.id,
            "i-0123456789abcdef0"
        )
        
        assert retrieved is not None
        assert retrieved.id == created.id
    
    async def test_list_by_account(self, test_db, test_account):
        """Test listing resources for an account"""
        repo = ResourceRepository(test_db)
        
        # Create multiple resources
        for i in range(3):
            resource = DiscoveredResource(
                cloud_account_id=test_account.id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.EC2_INSTANCE,
                provider_resource_id=f"i-{i:020d}",
                resource_name=f"instance-{i}",
                region="us-east-1",
                state="running",
                is_running=True
            )
            await repo.create(resource)
        
        resources, total = await repo.list_by_account(test_account.id)
        
        assert len(resources) == 3
        assert total == 3
    
    async def test_list_by_account_with_pagination(self, test_db, test_account):
        """Test listing with pagination"""
        repo = ResourceRepository(test_db)
        
        # Create 5 resources
        for i in range(5):
            resource = DiscoveredResource(
                cloud_account_id=test_account.id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.EC2_INSTANCE,
                provider_resource_id=f"i-{i:020d}",
                resource_name=f"instance-{i}",
                region="us-east-1",
                state="running",
                is_running=True
            )
            await repo.create(resource)
        
        # Page 1
        page1, total = await repo.list_by_account(test_account.id, skip=0, limit=2)
        assert len(page1) == 2
        assert total == 5
        
        # Page 2
        page2, _ = await repo.list_by_account(test_account.id, skip=2, limit=2)
        assert len(page2) == 2
    
    async def test_list_by_resource_type(self, test_db, test_account):
        """Test filtering by resource type"""
        repo = ResourceRepository(test_db)
        
        # Create EC2 instance
        ec2 = DiscoveredResource(
            cloud_account_id=test_account.id,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.EC2_INSTANCE,
            provider_resource_id="i-ec2-001",
            resource_name="web-server",
            region="us-east-1",
            state="running",
            is_running=True
        )
        await repo.create(ec2)
        
        # Create RDS database
        rds = DiscoveredResource(
            cloud_account_id=test_account.id,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.RDS_DATABASE,
            provider_resource_id="db-rds-001",
            resource_name="postgres-db",
            region="us-east-1",
            state="available",
            is_running=True
        )
        await repo.create(rds)
        
        # List EC2 only
        resources, total = await repo.list_by_type(
            test_account.id,
            ResourceType.EC2_INSTANCE
        )
        
        assert len(resources) == 1
        assert total == 1
        assert resources[0].resource_type == ResourceType.EC2_INSTANCE
    
    async def test_list_by_region(self, test_db, test_account):
        """Test filtering by region"""
        repo = ResourceRepository(test_db)
        
        # Create resources in different regions
        for region in ["us-east-1", "us-west-2", "eu-west-1"]:
            resource = DiscoveredResource(
                cloud_account_id=test_account.id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.EC2_INSTANCE,
                provider_resource_id=f"i-{region}",
                resource_name=f"instance-{region}",
                region=region,
                state="running",
                is_running=True
            )
            await repo.create(resource)
        
        # List us-east-1 only
        resources, total = await repo.list_by_region(test_account.id, "us-east-1")
        
        assert len(resources) == 1
        assert total == 1
        assert resources[0].region == "us-east-1"
    
    async def test_list_running_resources(self, test_db, test_account):
        """Test listing running resources only"""
        repo = ResourceRepository(test_db)
        
        # Create running resource
        running = DiscoveredResource(
            cloud_account_id=test_account.id,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.EC2_INSTANCE,
            provider_resource_id="i-running",
            resource_name="running-instance",
            region="us-east-1",
            state="running",
            is_running=True
        )
        await repo.create(running)
        
        # Create stopped resource
        stopped = DiscoveredResource(
            cloud_account_id=test_account.id,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.EC2_INSTANCE,
            provider_resource_id="i-stopped",
            resource_name="stopped-instance",
            region="us-east-1",
            state="stopped",
            is_running=False
        )
        await repo.create(stopped)
        
        # List running only
        resources, total = await repo.list_running(test_account.id)
        
        assert len(resources) == 1
        assert total == 1
        assert resources[0].is_running is True
    
    async def test_update_resource(self, test_db, sample_resource):
        """Test updating resource"""
        repo = ResourceRepository(test_db)
        
        created = await repo.create(sample_resource)
        updated = await repo.update(
            created.id,
            state="stopped",
            is_running=False
        )
        
        assert updated.state == "stopped"
        assert updated.is_running is False
        assert updated.last_updated > created.discovered_at
    
    async def test_delete_resource(self, test_db, sample_resource):
        """Test deleting resource"""
        repo = ResourceRepository(test_db)
        
        created = await repo.create(sample_resource)
        deleted = await repo.delete(created.id)
        
        assert deleted is True
        
        # Verify deletion
        retrieved = await repo.get_by_id(created.id)
        assert retrieved is None
    
    async def test_create_batch(self, test_db, test_account):
        """Test batch creating resources"""
        repo = ResourceRepository(test_db)
        
        resources = [
            DiscoveredResource(
                cloud_account_id=test_account.id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.EC2_INSTANCE,
                provider_resource_id=f"i-{i}",
                resource_name=f"instance-{i}",
                region="us-east-1",
                state="running",
                is_running=True
            )
            for i in range(5)
        ]
        
        created = await repo.create_batch(resources)
        
        assert len(created) == 5
        for resource in created:
            assert resource.id is not None
    
    async def test_delete_by_account(self, test_db, test_account):
        """Test deleting all resources for an account"""
        repo = ResourceRepository(test_db)
        
        # Create multiple resources
        for i in range(3):
            resource = DiscoveredResource(
                cloud_account_id=test_account.id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.EC2_INSTANCE,
                provider_resource_id=f"i-{i}",
                resource_name=f"instance-{i}",
                region="us-east-1",
                state="running",
                is_running=True
            )
            await repo.create(resource)
        
        # Delete all
        deleted_count = await repo.delete_by_account(test_account.id)
        
        assert deleted_count == 3
        
        # Verify
        resources, total = await repo.list_by_account(test_account.id)
        assert total == 0
    
    async def test_get_account_statistics(self, test_db, test_account):
        """Test getting resource statistics"""
        repo = ResourceRepository(test_db)
        
        # Create various resources
        ec2_us = DiscoveredResource(
            cloud_account_id=test_account.id,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.EC2_INSTANCE,
            provider_resource_id="i-ec2-us",
            resource_name="instance-us",
            region="us-east-1",
            state="running",
            is_running=True,
            estimated_monthly_cost=20.0
        )
        await repo.create(ec2_us)
        
        rds_us = DiscoveredResource(
            cloud_account_id=test_account.id,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.RDS_DATABASE,
            provider_resource_id="db-rds-us",
            resource_name="postgres-us",
            region="us-east-1",
            state="available",
            is_running=True,
            estimated_monthly_cost=50.0
        )
        await repo.create(rds_us)
        
        s3_eu = DiscoveredResource(
            cloud_account_id=test_account.id,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.S3_BUCKET,
            provider_resource_id="s3-bucket",
            resource_name="my-bucket",
            region="eu-west-1",
            state="active",
            is_running=True,
            estimated_monthly_cost=10.0
        )
        await repo.create(s3_eu)
        
        stopped_ec2 = DiscoveredResource(
            cloud_account_id=test_account.id,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.EC2_INSTANCE,
            provider_resource_id="i-stopped",
            resource_name="instance-stopped",
            region="us-west-2",
            state="stopped",
            is_running=False,
            estimated_monthly_cost=0.0
        )
        await repo.create(stopped_ec2)
        
        stats = await repo.get_account_statistics(test_account.id)
        
        assert stats["total_resources"] == 4
        assert stats["by_type"]["ec2_instance"] == 2
        assert stats["by_type"]["rds_database"] == 1
        assert stats["by_type"]["s3_bucket"] == 1
        assert stats["by_region"]["us-east-1"] == 2
        assert stats["by_region"]["eu-west-1"] == 1
        assert stats["by_region"]["us-west-2"] == 1
        assert stats["running"] == 3
        assert stats["stopped"] == 1
        assert stats["total_estimated_monthly_cost"] == 80.0
