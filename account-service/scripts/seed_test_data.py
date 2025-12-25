#!/usr/bin/env python3
"""
Seed script to add test data to the local database.
This creates a sample cloud account and inventory resources for UI testing.

Usage:
    python scripts/seed_test_data.py
"""

import asyncio
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# Set environment to development to use SQLite
os.environ.setdefault("ENVIRONMENT", "development")

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from app.core.config import settings
from app.models import CloudAccount, CloudProvider, OnboardingState, DiscoveredResource, ResourceType
from app.inventory.models_multicloud import (
    EC2Instance,
    S3Bucket,
    ResourceState,
)
from app.inventory.models import RDSInstance, VPC


async def seed_database():
    """Add test data to the database"""
    
    # Create engine and session factory
    print("Initializing database...")
    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=False,
        poolclass=NullPool,
    )
    
    async_session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    
    # Initialize database tables
    print("Creating database tables...")
    from sqlmodel import SQLModel
    import app.models  # noqa: F401
    from app.inventory.models_multicloud import EC2Instance, S3Bucket  # noqa: F401
    from app.inventory.models import RDSInstance, VPC  # noqa: F401
    
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    
    async with async_session_factory() as session:
        # Check if test data already exists
        from sqlalchemy import select
        
        existing = await session.execute(
            select(CloudAccount).where(CloudAccount.account_name == "Test AWS Account")
        )
        if existing.scalars().first():
            print("Test data already exists. Skipping...")
            return
        
        print("Creating test cloud account...")
        
        # Create a test AWS account
        test_account = CloudAccount(
            account_name="Test AWS Account",
            account_identifier="test-aws-001",
            contact_email="test@example.com",
            provider=CloudProvider.AWS,
            external_account_id="123456789012",
            organization_id="org-12345",
            organization_name="Test Organization",
            onboarding_status=OnboardingState.ACTIVE,
            onboarding_token="test-token-aws-001",
            external_id="test-external-id-123",
            provider_config={
                "account_number": "123456789012",
                "regions": ["us-east-1", "us-west-2"],
                "arn": "arn:aws:iam::123456789012:role/CloudAccountServiceRole",
            },
            is_active=True,
            role_arn="arn:aws:iam::123456789012:role/CloudAccountServiceRole",
            tags={"environment": "test", "team": "platform"},
        )
        
        session.add(test_account)
        await session.flush()  # Get the account ID
        account_id = test_account.id
        
        print(f"Created test account with ID: {account_id}")
        
        # Create test EC2 instances
        print("Creating test EC2 instances...")
        
        now = datetime.utcnow()
        launch_time = now - timedelta(days=30)
        
        ec2_instances = [
            EC2Instance(
                cloud_account_id=account_id,
                instance_id="i-0123456789abcdef0",
                instance_name="web-server-01",
                instance_type="t3.medium",
                state=ResourceState.RUNNING,
                region="us-east-1",
                availability_zone="us-east-1a",
                private_ip="10.0.1.100",
                public_ip="54.123.45.67",
                vpc_id="vpc-12345678",
                subnet_id="subnet-12345678",
                security_groups=["sg-12345678", "sg-87654321"],
                root_volume_id="vol-12345678",
                root_volume_size=100,
                root_volume_type="gp3",
                platform="linux",
                ami_id="ami-0c55b159cbfafe1f0",
                launch_time=launch_time,
                tags={
                    "Name": "web-server-01",
                    "Environment": "production",
                    "Team": "backend",
                },
                resource_metadata={
                    "cpu_count": 2,
                    "memory_gb": 4,
                    "monitoring_enabled": True,
                },
            ),
            EC2Instance(
                cloud_account_id=account_id,
                instance_id="i-0987654321fedcba0",
                instance_name="app-server-01",
                instance_type="t3.large",
                state=ResourceState.RUNNING,
                region="us-east-1",
                availability_zone="us-east-1b",
                private_ip="10.0.2.101",
                public_ip="54.234.56.78",
                vpc_id="vpc-12345678",
                subnet_id="subnet-87654321",
                security_groups=["sg-12345678"],
                root_volume_id="vol-87654321",
                root_volume_size=200,
                root_volume_type="gp3",
                platform="linux",
                ami_id="ami-0c55b159cbfafe1f0",
                launch_time=launch_time - timedelta(days=15),
                tags={
                    "Name": "app-server-01",
                    "Environment": "production",
                    "Team": "backend",
                },
                resource_metadata={
                    "cpu_count": 4,
                    "memory_gb": 8,
                    "monitoring_enabled": True,
                },
            ),
            EC2Instance(
                cloud_account_id=account_id,
                instance_id="i-0abc1234567890def",
                instance_name="dev-server-01",
                instance_type="t3.small",
                state=ResourceState.STOPPED,
                region="us-west-2",
                availability_zone="us-west-2a",
                private_ip="10.1.1.50",
                public_ip=None,
                vpc_id="vpc-87654321",
                subnet_id="subnet-11111111",
                security_groups=["sg-11111111"],
                root_volume_id="vol-11111111",
                root_volume_size=50,
                root_volume_type="gp2",
                platform="linux",
                ami_id="ami-0c55b159cbfafe1f0",
                launch_time=now - timedelta(days=60),
                tags={
                    "Name": "dev-server-01",
                    "Environment": "development",
                    "Team": "devops",
                },
                resource_metadata={
                    "cpu_count": 1,
                    "memory_gb": 2,
                    "monitoring_enabled": False,
                },
            ),
        ]
        
        for instance in ec2_instances:
            session.add(instance)
        
        # Create test S3 buckets
        print("Creating test S3 buckets...")
        
        s3_buckets = [
            S3Bucket(
                cloud_account_id=account_id,
                bucket_name="test-app-data-prod",
                region="us-east-1",
                creation_date=now - timedelta(days=180),
                versioning_enabled=True,
                mfa_delete_enabled=False,
                encryption_enabled=True,
                encryption_algorithm="AES256",
                public_access_blocked=True,
                tags={
                    "Environment": "production",
                    "DataClassification": "confidential",
                },
                resource_metadata={
                    "object_count": 5234,
                    "total_size_gb": 125.5,
                    "lifecycle_rules": True,
                },
            ),
            S3Bucket(
                cloud_account_id=account_id,
                bucket_name="test-app-logs",
                region="us-east-1",
                creation_date=now - timedelta(days=365),
                versioning_enabled=False,
                mfa_delete_enabled=False,
                encryption_enabled=True,
                encryption_algorithm="AES256",
                public_access_blocked=True,
                tags={
                    "Environment": "production",
                    "Purpose": "logging",
                },
                resource_metadata={
                    "object_count": 45234,
                    "total_size_gb": 523.2,
                    "lifecycle_rules": True,
                    "expiration_days": 90,
                },
            ),
            S3Bucket(
                cloud_account_id=account_id,
                bucket_name="test-backup-archive",
                region="us-west-2",
                creation_date=now - timedelta(days=120),
                versioning_enabled=True,
                mfa_delete_enabled=True,
                encryption_enabled=True,
                encryption_algorithm="aws:kms",
                public_access_blocked=True,
                tags={
                    "Environment": "backup",
                    "DataClassification": "critical",
                },
                resource_metadata={
                    "object_count": 1234,
                    "total_size_gb": 850.7,
                    "lifecycle_rules": True,
                    "kms_key_id": "arn:aws:kms:us-west-2:123456789012:key/12345678",
                },
            ),
        ]
        
        for bucket in s3_buckets:
            session.add(bucket)
        
        # Create test RDS instance
        print("Creating test RDS instances...")
        
        rds_instances = [
            RDSInstance(
                cloud_account_id=account_id,
                db_instance_identifier="prod-postgres-01",
                engine="postgres",
                engine_version="14.7",
                db_instance_class="db.t3.medium",
                state=ResourceState.RUNNING,
                region="us-east-1",
                availability_zone="us-east-1a",
                endpoint_address="prod-postgres-01.c123456789.us-east-1.rds.amazonaws.com",
                endpoint_port=5432,
                publicly_accessible=False,
                allocated_storage=100,
                storage_type="gp3",
                iops=3000,
                encryption_enabled=True,
                encryption_kms_key_id="arn:aws:kms:us-east-1:123456789012:key/12345678",
                ca_certificate_identifier="rds-ca-2019",
                security_groups=["sg-12345678"],
                tags={
                    "Name": "prod-postgres-01",
                    "Environment": "production",
                    "DataClassification": "critical",
                },
                resource_metadata={
                    "backup_retention_days": 30,
                    "backup_window": "03:00-04:00",
                    "multi_az": True,
                    "storage_type": "gp3",
                    "iops": 3000,
                },
            ),
            RDSInstance(
                cloud_account_id=account_id,
                db_instance_identifier="dev-mysql-01",
                engine="mysql",
                engine_version="8.0.32",
                db_instance_class="db.t3.small",
                state=ResourceState.RUNNING,
                region="us-west-2",
                availability_zone="us-west-2a",
                endpoint_address="dev-mysql-01.c987654321.us-west-2.rds.amazonaws.com",
                endpoint_port=3306,
                publicly_accessible=False,
                allocated_storage=50,
                storage_type="gp2",
                iops=None,
                encryption_enabled=True,
                encryption_kms_key_id=None,
                ca_certificate_identifier="rds-ca-2019",
                security_groups=["sg-11111111"],
                tags={
                    "Name": "dev-mysql-01",
                    "Environment": "development",
                    "DataClassification": "internal",
                },
                resource_metadata={
                    "backup_retention_days": 7,
                    "backup_window": "02:00-03:00",
                    "multi_az": False,
                    "storage_type": "gp2",
                },
            ),
        ]
        
        for rds in rds_instances:
            session.add(rds)
        
        # Create test VPCs
        print("Creating test VPCs...")
        
        vpcs = [
            VPC(
                cloud_account_id=account_id,
                vpc_id="vpc-12345678",
                state=ResourceState.RUNNING,
                cidr_block="10.0.0.0/16",
                secondary_cidr_blocks=["10.1.0.0/16"],
                region="us-east-1",
                dns_hostnames_enabled=True,
                dns_support_enabled=True,
                flow_logs_enabled=True,
                flow_logs_status="ACTIVE",
                tags={
                    "Name": "production-vpc",
                    "Environment": "production",
                },
                resource_metadata={
                    "subnet_count": 3,
                    "nat_gateway_count": 2,
                    "route_table_count": 4,
                },
            ),
            VPC(
                cloud_account_id=account_id,
                vpc_id="vpc-87654321",
                state=ResourceState.RUNNING,
                cidr_block="10.1.0.0/16",
                secondary_cidr_blocks=[],
                region="us-west-2",
                dns_hostnames_enabled=True,
                dns_support_enabled=True,
                flow_logs_enabled=False,
                flow_logs_status=None,
                tags={
                    "Name": "development-vpc",
                    "Environment": "development",
                },
                resource_metadata={
                    "subnet_count": 2,
                    "nat_gateway_count": 1,
                    "route_table_count": 2,
                },
            ),
        ]
        
        for vpc in vpcs:
            session.add(vpc)
        
        # Create generic DiscoveredResource entries for inventory summary
        # Note: PostgreSQL uses uppercase enum values for resource_type
        print("Creating generic discovered resources...")
        
        resources = [
            DiscoveredResource(
                cloud_account_id=account_id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.COMPUTE_INSTANCE,
                provider_resource_id="i-0123456789abcdef0",
                resource_name="web-server-01",
                region="us-east-1",
                state="running",
                is_running=True,
                tags={
                    "Name": "web-server-01",
                    "Environment": "production",
                },
                resource_metadata={"instance_type": "t3.medium"},
            ),
            DiscoveredResource(
                cloud_account_id=account_id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.COMPUTE_INSTANCE,
                provider_resource_id="i-0987654321fedcba0",
                resource_name="app-server-01",
                region="us-east-1",
                state="running",
                is_running=True,
                tags={
                    "Name": "app-server-01",
                    "Environment": "production",
                },
                resource_metadata={"instance_type": "t3.large"},
            ),
            DiscoveredResource(
                cloud_account_id=account_id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.COMPUTE_INSTANCE,
                provider_resource_id="i-0abc1234567890def",
                resource_name="dev-server-01",
                region="us-west-2",
                state="stopped",
                is_running=False,
                tags={
                    "Name": "dev-server-01",
                    "Environment": "development",
                },
                resource_metadata={"instance_type": "t3.small"},
            ),
            DiscoveredResource(
                cloud_account_id=account_id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.S3_BUCKET,
                provider_resource_id="test-app-data-prod",
                resource_name="test-app-data-prod",
                region="us-east-1",
                state="active",
                tags={
                    "Environment": "production",
                    "DataClassification": "confidential",
                },
                resource_metadata={"bucket_type": "data"},
            ),
            DiscoveredResource(
                cloud_account_id=account_id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.S3_BUCKET,
                provider_resource_id="test-app-logs",
                resource_name="test-app-logs",
                region="us-east-1",
                state="active",
                tags={
                    "Environment": "production",
                    "Purpose": "logging",
                },
                resource_metadata={"bucket_type": "logs"},
            ),
            DiscoveredResource(
                cloud_account_id=account_id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.S3_BUCKET,
                provider_resource_id="test-backup-archive",
                resource_name="test-backup-archive",
                region="us-west-2",
                state="active",
                tags={
                    "Environment": "backup",
                    "DataClassification": "critical",
                },
                resource_metadata={"bucket_type": "backup"},
            ),
            DiscoveredResource(
                cloud_account_id=account_id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.RDS_DATABASE,
                provider_resource_id="prod-postgres-01",
                resource_name="prod-postgres-01",
                region="us-east-1",
                state="running",
                is_running=True,
                tags={
                    "Environment": "production",
                    "DataClassification": "critical",
                },
                resource_metadata={"db_engine": "postgres", "version": "14.7"},
            ),
            DiscoveredResource(
                cloud_account_id=account_id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.RDS_DATABASE,
                provider_resource_id="dev-mysql-01",
                resource_name="dev-mysql-01",
                region="us-west-2",
                state="running",
                is_running=True,
                tags={
                    "Environment": "development",
                    "DataClassification": "internal",
                },
                resource_metadata={"db_engine": "mysql", "version": "8.0.32"},
            ),
            DiscoveredResource(
                cloud_account_id=account_id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.VPC,
                provider_resource_id="vpc-12345678",
                resource_name="production-vpc",
                region="us-east-1",
                state="running",
                is_running=True,
                tags={
                    "Name": "production-vpc",
                    "Environment": "production",
                },
                resource_metadata={"cidr_block": "10.0.0.0/16", "subnet_count": 3},
            ),
            DiscoveredResource(
                cloud_account_id=account_id,
                provider=CloudProvider.AWS,
                resource_type=ResourceType.VPC,
                provider_resource_id="vpc-87654321",
                resource_name="development-vpc",
                region="us-west-2",
                state="running",
                is_running=True,
                tags={
                    "Name": "development-vpc",
                    "Environment": "development",
                },
                resource_metadata={"cidr_block": "10.1.0.0/16", "subnet_count": 2},
            ),
        ]
        
        for resource in resources:
            session.add(resource)
        
        # Commit all changes
        await session.commit()
    
    # Close the engine
    await engine.dispose()
    
    print("\n" + "="*60)
    print("✓ Test data seeded successfully!")
    print("="*60)
    print(f"\nCreated:")
    print(f"  • 1 Cloud Account (AWS)")
    print(f"  • 3 EC2 Instances (2 running, 1 stopped)")
    print(f"  • 3 S3 Buckets")
    print(f"  • 2 RDS Databases")
    print(f"  • 2 VPCs")
    print(f"  • 10 Generic Resources (for inventory summary)")
    print(f"\nAccount Details:")
    print(f"  • Name: Test AWS Account")
    print(f"  • Identifier: test-aws-001")
    print(f"  • AWS Account ID: 123456789012")
    print(f"  • Status: active")
    print(f"\nYou can now:")
    print(f"  1. Start the backend: python -m uvicorn src.app.main:app --reload --port 8001")
    print(f"  2. Start the frontend: npm run dev (from cloud-web-ui)")
    print(f"  3. Navigate to Inventory page to see the test data")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(seed_database())
