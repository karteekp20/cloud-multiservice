"""Unit Tests for Inventory Service

Comprehensive tests for async inventory service with mocking.
"""

import pytest
import asyncio
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime, UTC

from sqlmodel import Session, create_engine, SQLModel, select
from sqlmodel.pool import StaticPool

from app.models import CloudAccount, OnboardingState, CloudProvider
from app.inventory.models import EC2Instance, S3Bucket, ScanResult, ScanStatus
from app.inventory.service_async import AsyncInventoryService
from app.inventory.repositories import EC2Repository, S3Repository


# Fixtures

@pytest.fixture
def in_memory_db():
    """Create in-memory SQLite database for testing"""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def verified_account(in_memory_db: Session) -> CloudAccount:
    """Create a verified test account"""
    account = CloudAccount(
        account_name="Test Account",
        account_identifier="test-001",
        contact_email="test@example.com",
        provider=CloudProvider.AWS,
        external_account_id="123456789012",
        onboarding_token="test-token",
        external_id="test-external-id",
        role_arn="arn:aws:iam::123456789012:role/OnboardingRole",
        onboarding_status=OnboardingState.VERIFIED,
        organization_id="org-001"
    )
    in_memory_db.add(account)
    in_memory_db.commit()
    in_memory_db.refresh(account)
    return account


@pytest.fixture
def inventory_service(in_memory_db: Session) -> AsyncInventoryService:
    """Create inventory service with in-memory database"""
    return AsyncInventoryService(in_memory_db)


# Tests

class TestAsyncInventoryService:
    """Test AsyncInventoryService"""
    
    @pytest.mark.asyncio
    async def test_initialization(self, inventory_service: AsyncInventoryService):
        """Test service initialization"""
        assert inventory_service.auth_service is not None
        assert inventory_service.registry is not None
        assert inventory_service.settings is not None
        assert inventory_service.executor is not None
    
    @pytest.mark.asyncio
    async def test_discover_resources_with_mock(
        self,
        inventory_service: AsyncInventoryService,
        verified_account: CloudAccount
    ):
        """Test resource discovery with mocked handlers"""
        
        # Mock handler
        mock_handler = AsyncMock()
        mock_handler.discover = AsyncMock(return_value=[
            {
                'instance_id': 'i-001',
                'instance_name': 'test-instance',
                'instance_type': 't3.micro',
                'state': 'running',
                'region': 'us-east-1',
                'availability_zone': 'us-east-1a',
                'private_ip': '10.0.0.1',
                'public_ip': None,
                'vpc_id': 'vpc-001',
                'subnet_id': 'subnet-001',
                'security_groups': [],
                'root_volume_id': None,
                'ami_id': 'ami-001',
                'kernel_id': None,
                'launch_time': datetime.now(UTC),
                'platform': 'linux',
                'resource_metadata': {},
                'tags': {},
                'cloud_account_id': verified_account.id
            }
        ])
        
        # Replace handler
        inventory_service.registry._handlers['ec2'] = mock_handler
        
        # Run discovery
        result = await inventory_service.discover_all_resources(
            verified_account,
            resource_types=['ec2']
        )
        
        # Assertions
        assert result['status'] == 'success'
        assert result['account_id'] == verified_account.id
        assert 'ec2' in result['resources_discovered']
    
    @pytest.mark.asyncio
    async def test_discover_with_errors(
        self,
        inventory_service: AsyncInventoryService,
        verified_account: CloudAccount
    ):
        """Test discovery with handler errors"""
        
        # Mock failing handler
        mock_handler = AsyncMock()
        mock_handler.discover = AsyncMock(
            side_effect=Exception("AWS API Error")
        )
        
        inventory_service.registry._handlers['ec2'] = mock_handler
        
        result = await inventory_service.discover_all_resources(
            verified_account,
            resource_types=['ec2']
        )
        
        # Should still succeed (partial)
        assert result['status'] == 'partial'
        assert len(result['errors']) > 0
        assert result['resources_discovered']['ec2'] == 0
    
    @pytest.mark.asyncio
    async def test_get_inventory_cached(
        self,
        inventory_service: AsyncInventoryService,
        verified_account: CloudAccount,
        in_memory_db: Session
    ):
        """Test inventory caching"""
        
        # Add test data
        instance = EC2Instance(
            cloud_account_id=verified_account.id,
            instance_id='i-001',
            instance_type='t3.micro',
            state='running',
            region='us-east-1',
            availability_zone='us-east-1a',
            launch_time=datetime.now(UTC)
        )
        in_memory_db.add(instance)
        in_memory_db.commit()
        
        # First call - should hit DB
        inventory1 = await inventory_service.get_account_inventory(verified_account.id)
        assert inventory1['resources']['ec2_instances'] == 1
        
        # Second call - should use cache
        inventory2 = await inventory_service.get_account_inventory(verified_account.id)
        assert inventory2['resources']['ec2_instances'] == 1
    
    @pytest.mark.asyncio
    async def test_get_resource_details(
        self,
        inventory_service: AsyncInventoryService,
        verified_account: CloudAccount,
        in_memory_db: Session
    ):
        """Test getting resource details"""
        
        # Add test data
        instance = EC2Instance(
            cloud_account_id=verified_account.id,
            instance_id='i-001',
            instance_type='t3.micro',
            state='running',
            region='us-east-1',
            availability_zone='us-east-1a',
            launch_time=datetime.now(UTC)
        )
        in_memory_db.add(instance)
        in_memory_db.commit()
        in_memory_db.refresh(instance)
        
        # Get details
        details = await inventory_service.get_resource_details('ec2', instance.id)
        
        assert details is not None
        assert details['resource']['instance_id'] == 'i-001'
        assert 'vulnerabilities' in details


class TestEC2Repository:
    """Test EC2 repository persistence"""
    
    def test_save_and_retrieve(self, in_memory_db: Session, verified_account: CloudAccount):
        """Test saving and retrieving EC2 instances"""
        
        repo = EC2Repository(in_memory_db)
        
        # Create and save
        instance = EC2Instance(
            cloud_account_id=verified_account.id,
            instance_id='i-test-001',
            instance_type='t3.medium',
            state='running',
            region='us-east-1',
            availability_zone='us-east-1a',
            private_ip='10.0.0.1',
            public_ip='54.123.45.67',
            launch_time=datetime.now(UTC)
        )
        
        saved = repo.save(instance)
        assert saved.id is not None
        
        # Retrieve
        retrieved = repo.get_by_instance_id('i-test-001')
        assert retrieved is not None
        assert retrieved.instance_id == 'i-test-001'
        assert retrieved.instance_type == 't3.medium'
    
    def test_bulk_save(self, in_memory_db: Session, verified_account: CloudAccount):
        """Test bulk saving instances"""
        
        repo = EC2Repository(in_memory_db)
        
        # Create multiple instances
        instances = [
            EC2Instance(
                cloud_account_id=verified_account.id,
                instance_id=f'i-bulk-{i}',
                instance_type='t3.micro',
                state='running',
                region='us-east-1',
                availability_zone='us-east-1a',
                launch_time=datetime.now(UTC)
            )
            for i in range(5)
        ]
        
        # Bulk save
        repo.bulk_save(instances)
        
        # Verify
        all_instances = repo.get_by_account(verified_account.id)
        assert len(all_instances) == 5
    
    def test_get_by_account(self, in_memory_db: Session, verified_account: CloudAccount):
        """Test querying by account"""
        
        repo = EC2Repository(in_memory_db)
        
        # Add instances
        for i in range(3):
            instance = EC2Instance(
                cloud_account_id=verified_account.id,
                instance_id=f'i-acc-{i}',
                instance_type='t3.micro',
                state='running',
                region='us-east-1',
                availability_zone='us-east-1a',
                launch_time=datetime.now(UTC)
            )
            in_memory_db.add(instance)
        
        in_memory_db.commit()
        
        # Query
        instances = repo.get_by_account(verified_account.id)
        assert len(instances) == 3
    
    def test_get_running_instances(self, in_memory_db: Session, verified_account: CloudAccount):
        """Test filtering running instances"""
        
        repo = EC2Repository(in_memory_db)
        
        # Add mixed instances with unique IDs
        for idx, state in enumerate(['running', 'stopped', 'running']):
            instance = EC2Instance(
                cloud_account_id=verified_account.id,
                instance_id=f'i-state-{state}-{idx}',
                instance_type='t3.micro',
                state=state,
                region='us-east-1',
                availability_zone='us-east-1a',
                launch_time=datetime.now(UTC)
            )
            in_memory_db.add(instance)
        
        in_memory_db.commit()
        
        # Query
        running = repo.get_running_instances(verified_account.id)
        assert len(running) == 2
        assert all(i.state == 'running' for i in running)


class TestS3Repository:
    """Test S3 repository persistence"""
    
    def test_save_and_retrieve(self, in_memory_db: Session, verified_account: CloudAccount):
        """Test saving and retrieving S3 buckets"""
        
        repo = S3Repository(in_memory_db)
        
        # Create and save
        bucket = S3Bucket(
            cloud_account_id=verified_account.id,
            bucket_name='test-bucket-001',
            region='us-east-1',
            creation_date=datetime.now(UTC),
            encryption_enabled=True,
            encryption_algorithm='AES256'
        )
        
        saved = repo.save(bucket)
        assert saved.id is not None
        
        # Retrieve
        retrieved = repo.get_by_name('test-bucket-001')
        assert retrieved is not None
        assert retrieved.bucket_name == 'test-bucket-001'
    
    def test_get_unencrypted_buckets(self, in_memory_db: Session, verified_account: CloudAccount):
        """Test querying unencrypted buckets"""
        
        repo = S3Repository(in_memory_db)
        
        # Add buckets with unique names
        for idx, encrypted in enumerate([True, False, False]):
            bucket = S3Bucket(
                cloud_account_id=verified_account.id,
                bucket_name=f'bucket-{encrypted}-{idx}',
                region='us-east-1',
                creation_date=datetime.now(UTC),
                encryption_enabled=encrypted
            )
            in_memory_db.add(bucket)
        
        in_memory_db.commit()
        
        # Query
        unencrypted = repo.get_unencrypted_buckets(verified_account.id)
        assert len(unencrypted) == 2


class TestConcurrency:
    """Test concurrency and async patterns"""
    
    @pytest.mark.asyncio
    async def test_concurrent_discovery(self):
        """Test concurrent resource discovery"""
        import time
        import uuid
        
        # Create fresh database for this test
        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        SQLModel.metadata.create_all(engine)
        session = Session(engine)
        
        # Create fresh account
        account = CloudAccount(
            account_name="Concurrent Test Account",
            account_identifier=f"test-{uuid.uuid4()}",
            contact_email="test@example.com",
            provider=CloudProvider.AWS,
            external_account_id="123456789012",
            onboarding_token="test-token",
            external_id="test-external-id",
            role_arn="arn:aws:iam::123456789012:role/OnboardingRole",
            onboarding_status=OnboardingState.VERIFIED,
        )
        session.add(account)
        session.commit()
        
        service = AsyncInventoryService(session)
        
        # Mock handlers with unique IDs
        async def mock_discover_ec2(*args, **kwargs):
            await asyncio.sleep(0.05)
            return [{
                'instance_id': f'i-concurrent-{uuid.uuid4().hex[:8]}',
                'instance_type': 't3.micro',
                'state': 'running',
                'region': 'us-east-1',
                'availability_zone': 'us-east-1a',
                'launch_time': datetime.now(UTC),
                'cloud_account_id': account.id,
                'resource_metadata': {},
                'tags': {}
            }]
        
        ec2_handler = AsyncMock()
        ec2_handler.discover = mock_discover_ec2
        service.registry._handlers['ec2'] = ec2_handler
        
        # Run discovery
        start = time.time()
        result = await service.discover_all_resources(account, resource_types=['ec2'])
        elapsed = time.time() - start
        
        assert result['status'] in ['success', 'partial']
        assert elapsed < 2.0  # Should be reasonably fast
    
    @pytest.mark.asyncio
    async def test_multiple_concurrent_accounts(
        self,
        inventory_service: AsyncInventoryService,
        in_memory_db: Session
    ):
        """Test handling multiple accounts concurrently"""
        
        # Create multiple accounts
        accounts = []
        for i in range(3):
            account = CloudAccount(
                account_name=f"Test Account {i}",
                account_identifier=f"test-{i}",
                contact_email=f"test{i}@example.com",
                provider=CloudProvider.AWS,
                external_account_id=f"12345678901{i}",
                onboarding_token=f"token-{i}",
                external_id=f"extid-{i}",
                role_arn=f"arn:aws:iam::12345678901{i}:role/Role",
                onboarding_status=OnboardingState.VERIFIED
            )
            in_memory_db.add(account)
            accounts.append(account)
        
        in_memory_db.commit()
        
        # Run concurrent inventory checks
        tasks = [
            inventory_service.get_account_inventory(account.id)
            for account in accounts
        ]
        
        results = await asyncio.gather(*tasks)
        
        assert len(results) == 3
        assert all('resources' in r for r in results)


class TestPerformance:
    """Test performance characteristics"""
    
    def test_bulk_insert_performance(self, in_memory_db: Session, verified_account: CloudAccount):
        """Test bulk insert performance"""
        
        repo = EC2Repository(in_memory_db)
        
        # Create many instances
        instances = [
            EC2Instance(
                cloud_account_id=verified_account.id,
                instance_id=f'i-perf-{i}',
                instance_type='t3.micro',
                state='running',
                region='us-east-1',
                availability_zone='us-east-1a',
                launch_time=datetime.now(UTC)
            )
            for i in range(1000)
        ]
        
        # Bulk save
        import time
        start = time.time()
        repo.bulk_save(instances)
        elapsed = time.time() - start
        
        # Should complete in reasonable time (< 5s)
        assert elapsed < 5.0
        
        # Verify all saved
        all_instances = repo.get_by_account(verified_account.id)
        assert len(all_instances) == 1000
    
    def test_query_performance(self, in_memory_db: Session, verified_account: CloudAccount):
        """Test query performance with indexes"""
        
        repo = EC2Repository(in_memory_db)
        
        # Add instances
        for i in range(500):
            instance = EC2Instance(
                cloud_account_id=verified_account.id,
                instance_id=f'i-query-{i}',
                instance_type='t3.micro',
                state='running' if i % 2 else 'stopped',
                region='us-east-1',
                availability_zone='us-east-1a',
                launch_time=datetime.now(UTC)
            )
            in_memory_db.add(instance)
        
        in_memory_db.commit()
        
        # Query
        import time
        
        start = time.time()
        results = repo.get_running_instances(verified_account.id)
        elapsed = time.time() - start
        
        # Should be fast with indexes (< 100ms)
        assert elapsed < 0.1
        assert len(results) == 250
