"""Inventory Routes - Query discovered cloud resources

Provides endpoints to view, filter, and analyze discovered resources
across AWS, Azure, and GCP.
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import Session, select
from typing import List, Optional
from datetime import datetime

from app.core.logging import get_logger
from app.core.database import get_db
from app.models import CloudAccount, DiscoveredResource, CloudProvider, ResourceType
from app.inventory.service_async import AsyncInventoryService
from app.inventory.models_multicloud import (
    ResourceState,
    EC2Instance,
    S3Bucket,
    AzureVirtualMachine,
    AzureStorageAccount,
    GCPComputeInstance,
    GCPCloudStorage,
)

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


# ==================== Response Schemas ====================

class ResourceResponse:
    """Resource response model"""
    def __init__(self, resource: DiscoveredResource):
        self.id = resource.id
        self.cloud_provider = resource.provider.value
        self.resource_type = resource.resource_type.value
        self.resource_id = resource.provider_resource_id
        self.resource_name = resource.resource_name
        self.region = resource.region
        self.state = resource.state
        self.discovered_at = resource.discovered_at
        self.resource_metadata = resource.resource_metadata


# ==================== Helper Functions ====================

async def get_account_or_404(account_id: int, session: AsyncSession):
    """Get account or raise 404"""
    account = await session.get(CloudAccount, account_id)
    if not account:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    return account


# ==================== Inventory Endpoints ====================

@router.get("/accounts/{account_id}/resources")
async def list_resources(
    account_id: int,
    cloud_provider: Optional[CloudProvider] = Query(None),
    resource_type: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    region: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    offset: int = Query(0),
    session: AsyncSession = Depends(get_db),
):
    """List discovered resources for an account using unified CloudResource model

    Query parameters:
    - cloud_provider: Filter by AWS/Azure/GCP
    - resource_type: Filter by compute_instance, s3_bucket, vpc, etc.
    - state: Filter by running, stopped, active, etc.
    - region: Filter by region
    - limit: Max results (default 100, max 1000)
    - offset: Pagination offset
    """
    try:
        from app.models import CloudResource

        # Verify account exists
        await get_account_or_404(account_id, session)

        # Build query using new CloudResource model
        query = select(CloudResource).where(
            CloudResource.account_id == account_id,
            CloudResource.is_deleted == False  # Exclude soft-deleted resources
        )

        # Apply filters
        if cloud_provider:
            query = query.where(CloudResource.cloud_provider == cloud_provider.value)
        if resource_type:
            query = query.where(CloudResource.resource_type == resource_type)
        if state:
            query = query.where(CloudResource.state == state)
        if region:
            query = query.where(CloudResource.region == region)

        # Get total count before pagination
        from sqlalchemy import func
        count_query = select(func.count()).select_from(CloudResource).where(
            CloudResource.account_id == account_id,
            CloudResource.is_deleted == False
        )
        if cloud_provider:
            count_query = count_query.where(CloudResource.cloud_provider == cloud_provider.value)
        if resource_type:
            count_query = count_query.where(CloudResource.resource_type == resource_type)
        if state:
            count_query = count_query.where(CloudResource.state == state)
        if region:
            count_query = count_query.where(CloudResource.region == region)

        total_count = (await session.execute(count_query)).scalar()

        # Apply pagination
        query = query.offset(offset).limit(limit)

        resources = (await session.execute(query)).scalars().all()

        logger.info(
            f"Listed {len(resources)} resources for account {account_id} (total: {total_count})",
            extra={"account_id": account_id, "count": len(resources), "total": total_count}
        )

        return {
            "count": total_count,  # Total count across all pages
            "offset": offset,
            "limit": limit,
            "resources": [
                {
                    "id": r.id,
                    "cloud_provider": r.cloud_provider,
                    "resource_type": r.resource_type,
                    "resource_id": r.resource_id,
                    "resource_name": r.resource_name,
                    "region": r.region,
                    "state": r.state,
                    "discovered_at": r.discovered_at,
                    "last_synced_at": r.last_synced_at,
                    "tags": r.tags,
                    "resource_config": r.resource_config,  # Include full JSONB config
                }
                for r in resources
            ]
        }
    except Exception as e:
        logger.error(f"Error listing resources: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts/{account_id}/summary")
async def get_inventory_summary(
    account_id: int,
    session: AsyncSession = Depends(get_db),
):
    """Get inventory summary statistics from unified CloudResource model

    Returns:
    - Total resource count
    - Count by cloud provider
    - Count by resource type
    - Count by state
    - Count by region
    """
    try:
        from app.models import CloudResource

        # Verify account exists
        result = await session.execute(
            select(CloudAccount).where(CloudAccount.id == account_id)
        )
        if not result.scalars().first():
            raise HTTPException(status_code=404, detail="Account not found")

        # Get all active resources using new CloudResource model
        result = await session.execute(
            select(CloudResource).where(
                CloudResource.account_id == account_id,
                CloudResource.is_deleted == False
            )
        )
        resources = result.scalars().all()

        if not resources:
            return {
                "total_resources": 0,
                "by_cloud": {},
                "by_type": {},
                "by_state": {},
                "by_region": {},
                "last_updated": datetime.utcnow().isoformat()
            }

        # Aggregate statistics
        by_cloud = {}
        by_type = {}
        by_state = {}
        by_region = {}

        for r in resources:
            # Count by cloud provider
            by_cloud[r.cloud_provider] = by_cloud.get(r.cloud_provider, 0) + 1

            # Count by resource type
            by_type[r.resource_type] = by_type.get(r.resource_type, 0) + 1

            # Count by state
            by_state[r.state] = by_state.get(r.state, 0) + 1

            # Count by region
            by_region[r.region] = by_region.get(r.region, 0) + 1

        return {
            "total_resources": len(resources),
            "by_cloud": by_cloud,
            "by_type": by_type,
            "by_state": by_state,
            "by_region": by_region,
            "last_updated": datetime.utcnow().isoformat()
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting summary: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts/{account_id}/compute")
async def list_compute_resources(
    account_id: int,
    cloud_provider: Optional[CloudProvider] = Query(None),
    state: Optional[str] = Query(None),
    region: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    session: AsyncSession = Depends(get_db),
):
    """List compute resources (EC2, VMs, GCP instances) from unified CloudResource model"""
    try:
        from app.models import CloudResource

        await get_account_or_404(account_id, session)

        query = select(CloudResource).where(
            (CloudResource.account_id == account_id) &
            (CloudResource.resource_type == "compute_instance") &
            (CloudResource.is_deleted == False)
        )

        if cloud_provider:
            query = query.where(CloudResource.cloud_provider == cloud_provider.value)
        if state:
            query = query.where(CloudResource.state == state)
        if region:
            query = query.where(CloudResource.region == region)

        query = query.limit(limit)
        resources = (await session.execute(query)).scalars().all()

        return {
            "count": len(resources),
            "resources": [
                {
                    "id": r.id,
                    "cloud_provider": r.cloud_provider,
                    "resource_id": r.resource_id,
                    "resource_name": r.resource_name,
                    "region": r.region,
                    "availability_zone": r.availability_zone,
                    "state": r.state,
                    "instance_type": r.resource_config.get("instance_type"),
                    "private_ip": r.resource_config.get("private_ip"),
                    "public_ip": r.resource_config.get("public_ip"),
                    "vpc_id": r.resource_config.get("vpc_id"),
                    "discovered_at": r.discovered_at,
                    "last_synced_at": r.last_synced_at,
                }
                for r in resources
            ]
        }
    except Exception as e:
        logger.error(f"Error listing compute resources: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts/{account_id}/storage")
async def list_storage_resources(
    account_id: int,
    cloud_provider: Optional[CloudProvider] = Query(None),
    state: Optional[str] = Query(None),
    region: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    session: AsyncSession = Depends(get_db),
):
    """List storage resources (S3, Blob Storage, Cloud Storage) from unified CloudResource model"""
    from app.models import CloudResource

    try:
        await get_account_or_404(account_id, session)

        query = select(CloudResource).where(
            (CloudResource.account_id == account_id) &
            (CloudResource.resource_type == "s3_bucket") &
            (CloudResource.is_deleted == False)
        )

        if cloud_provider:
            query = query.where(CloudResource.cloud_provider == cloud_provider.value)
        if state:
            query = query.where(CloudResource.state == state)
        if region:
            query = query.where(CloudResource.region == region)

        query = query.limit(limit)
        resources = (await session.execute(query)).scalars().all()

        return {
            "count": len(resources),
            "resources": [
                {
                    "id": r.id,
                    "cloud_provider": r.cloud_provider,
                    "resource_id": r.resource_id,
                    "resource_name": r.resource_name,
                    "region": r.region,
                    "state": r.state,
                    "size_gb": r.resource_config.get("size_gb"),
                    "encryption_enabled": r.resource_config.get("encryption_enabled"),
                    "versioning_enabled": r.resource_config.get("versioning_enabled"),
                    "discovered_at": r.discovered_at,
                }
                for r in resources
            ]
        }
    except Exception as e:
        logger.error(f"Error listing storage resources: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts/{account_id}/databases")
async def list_databases(
    account_id: int,
    cloud_provider: Optional[CloudProvider] = Query(None),
    state: Optional[str] = Query(None),
    region: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    session: AsyncSession = Depends(get_db),
):
    """List all databases (RDS, Azure CosmosDB, GCP Cloud SQL) from unified CloudResource model"""
    from app.models import CloudResource

    try:
        await get_account_or_404(account_id, session)

        query = select(CloudResource).where(
            (CloudResource.account_id == account_id) &
            (CloudResource.resource_type == "rds_database") &
            (CloudResource.is_deleted == False)
        )

        if cloud_provider:
            query = query.where(CloudResource.cloud_provider == cloud_provider.value)
        if state:
            query = query.where(CloudResource.state == state)
        if region:
            query = query.where(CloudResource.region == region)

        query = query.limit(limit)
        databases = (await session.execute(query)).scalars().all()

        return {
            "count": len(databases),
            "resources": [
                {
                    "id": r.id,
                    "cloud_provider": r.cloud_provider,
                    "resource_id": r.resource_id,
                    "resource_name": r.resource_name,
                    "region": r.region,
                    "state": r.state,
                    "engine": r.resource_config.get("engine"),
                    "engine_version": r.resource_config.get("engine_version"),
                    "db_instance_class": r.resource_config.get("db_instance_class"),
                    "encryption_enabled": r.resource_config.get("encryption_enabled"),
                    "publicly_accessible": r.resource_config.get("publicly_accessible"),
                    "discovered_at": r.discovered_at,
                }
                for r in databases
            ]
        }
    except Exception as e:
        logger.error(f"Error listing databases: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts/{account_id}/network")
async def list_network_resources(
    account_id: int,
    cloud_provider: Optional[CloudProvider] = Query(None),
    region: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    session: AsyncSession = Depends(get_db),
):
    """List network resources (VPCs, Security Groups, Load Balancers) from unified CloudResource model"""
    from app.models import CloudResource

    try:
        await get_account_or_404(account_id, session)

        query = select(CloudResource).where(
            (CloudResource.account_id == account_id) &
            (CloudResource.resource_type == "vpc") &
            (CloudResource.is_deleted == False)
        )

        if cloud_provider:
            query = query.where(CloudResource.cloud_provider == cloud_provider.value)
        if region:
            query = query.where(CloudResource.region == region)

        query = query.limit(limit)
        resources = (await session.execute(query)).scalars().all()

        return {
            "count": len(resources),
            "resources": [
                {
                    "id": r.id,
                    "cloud_provider": r.cloud_provider,
                    "resource_id": r.resource_id,
                    "resource_name": r.resource_name,
                    "region": r.region,
                    "state": r.state,
                    "cidr_block": r.resource_config.get("cidr_block"),
                    "dns_hostnames_enabled": r.resource_config.get("dns_hostnames_enabled"),
                    "dns_support_enabled": r.resource_config.get("dns_support_enabled"),
                    "discovered_at": r.discovered_at,
                }
                for r in resources
            ]
        }
    except Exception as e:
        logger.error(f"Error listing network resources: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts/{account_id}/resources/{resource_id}")
async def get_resource_details(
    account_id: int,
    resource_id: int,
    session: AsyncSession = Depends(get_db),
):
    """Get detailed information about a specific resource from unified CloudResource model"""
    from app.models import CloudResource

    try:
        await get_account_or_404(account_id, session)

        result = await session.execute(
            select(CloudResource).where(
                (CloudResource.id == resource_id) &
                (CloudResource.account_id == account_id) &
                (CloudResource.is_deleted == False)
            )
        )
        resource = result.scalars().first()

        if not resource:
            raise HTTPException(status_code=404, detail="Resource not found")

        return {
            "id": resource.id,
            "cloud_provider": resource.cloud_provider,
            "resource_type": resource.resource_type,
            "resource_id": resource.resource_id,
            "resource_name": resource.resource_name,
            "region": resource.region,
            "availability_zone": resource.availability_zone,
            "state": resource.state,
            "tags": resource.tags,
            "resource_config": resource.resource_config,  # Full JSONB config
            "discovered_at": resource.discovered_at,
            "last_synced_at": resource.last_synced_at,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting resource details: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts/{account_id}/ec2")
async def list_ec2_instances(
    account_id: int,
    state: Optional[ResourceState] = Query(None),
    region: Optional[str] = Query(None),
    limit: int = Query(100, le=1000),
    session: AsyncSession = Depends(get_db),
):
    """List EC2 instances for AWS account from unified CloudResource model"""
    from app.models import CloudResource

    try:
        await get_account_or_404(account_id, session)

        query = select(CloudResource).where(
            (CloudResource.account_id == account_id) &
            (CloudResource.resource_type == "compute_instance") &
            (CloudResource.cloud_provider == "aws") &
            (CloudResource.is_deleted == False)
        )

        if state:
            state_str = state.value if hasattr(state, 'value') else str(state)
            query = query.where(CloudResource.state == state_str)
        if region:
            query = query.where(CloudResource.region == region)

        query = query.limit(limit)
        instances = (await session.execute(query)).scalars().all()

        return {
            "count": len(instances),
            "resources": [
                {
                    "id": i.id,
                    "instance_id": i.resource_id,
                    "instance_type": i.resource_config.get("instance_type"),
                    "state": i.state,
                    "region": i.region,
                    "private_ip": i.resource_config.get("private_ip"),
                    "public_ip": i.resource_config.get("public_ip"),
                    "vpc_id": i.resource_config.get("vpc_id"),
                    "tags": i.tags,
                    "discovered_at": i.discovered_at,
                }
                for i in instances
            ]
        }
    except Exception as e:
        logger.error(f"Error listing EC2 instances: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/accounts/{account_id}/s3")
async def list_s3_buckets(
    account_id: int,
    region: Optional[str] = Query(None),
    encryption_enabled: Optional[bool] = Query(None),
    limit: int = Query(100, le=1000),
    session: AsyncSession = Depends(get_db),
):
    """List S3 buckets for AWS account from unified CloudResource model"""
    from app.models import CloudResource
    from sqlalchemy import cast, Boolean

    try:
        await get_account_or_404(account_id, session)

        query = select(CloudResource).where(
            (CloudResource.account_id == account_id) &
            (CloudResource.resource_type == "s3_bucket") &
            (CloudResource.cloud_provider == "aws") &
            (CloudResource.is_deleted == False)
        )

        if region:
            query = query.where(CloudResource.region == region)
        if encryption_enabled is not None:
            # Query JSONB field for encryption_enabled
            query = query.where(
                cast(CloudResource.resource_config["encryption_enabled"].astext, Boolean) == encryption_enabled
            )

        query = query.limit(limit)
        buckets = (await session.execute(query)).scalars().all()

        return {
            "count": len(buckets),
            "resources": [
                {
                    "id": b.id,
                    "bucket_name": b.resource_id,
                    "region": b.region,
                    "encryption_enabled": b.resource_config.get("encryption_enabled"),
                    "versioning_enabled": b.resource_config.get("versioning_enabled"),
                    "public_access_blocked": (
                        b.resource_config.get("block_public_acls") and
                        b.resource_config.get("block_public_policy") and
                        b.resource_config.get("ignore_public_acls") and
                        b.resource_config.get("restrict_public_buckets")
                    ),
                    "tags": b.tags,
                    "discovered_at": b.discovered_at,
                }
                for b in buckets
            ]
        }
    except Exception as e:
        logger.error(f"Error listing S3 buckets: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/accounts/{account_id}/sync")
async def trigger_inventory_sync(
    account_id: int,
    session: AsyncSession = Depends(get_db),
):
    """Trigger inventory sync for an account - discovers AND saves resources to database"""
    try:
        account = await get_account_or_404(account_id, session)

        # Import and use the onboarding strategy which has working resource discovery
        from app.services.onboarding_factory import OnboardingStrategyFactory
        from app.core.enums import CloudProvider

        strategy = OnboardingStrategyFactory.create_strategy(CloudProvider.AWS.value)

        # Discover resources using the working discovery method
        role_arn = account.role_arn
        if not role_arn:
            raise HTTPException(status_code=400, detail="Account does not have a role ARN. Please verify the account first.")

        # Extract role name from ARN
        role_name = role_arn.split("/")[-1]
        external_id = account.external_id

        # Run discovery
        logger.info(f"Starting resource discovery for account {account_id}")
        resources = await strategy.discover_resources(
            account_id=str(account.id),
            aws_account_number=account.external_account_id,
            role_name=role_name,
            external_id=external_id
        )

        # Save discovered resources using NEW simplified JSONB approach
        from app.services.resource_persistence_service import ResourcePersistenceService
        from app.models import CloudProvider as CloudProviderModel

        persistence_service = ResourcePersistenceService(session)
        saved_counts = await persistence_service.save_resources(
            account_id=account_id,
            cloud_provider=CloudProviderModel.AWS,
            resources=resources
        )

        # Update account metadata
        account.last_resource_sync = datetime.utcnow()
        account.resource_sync_status = "completed"
        account.resources_count = saved_counts.get("total_saved", 0)
        session.add(account)
        await session.commit()

        logger.info(
            f"Inventory sync completed for account {account_id}",
            extra={"saved_counts": saved_counts}
        )

        return {
            "status": "sync_completed",
            "account_id": account_id,
            "message": f"Resource discovery and persistence completed for {account.account_name}",
            "discovered": {
                "ec2_instances": len(resources.get("ec2_instances", [])),
                "s3_buckets": len(resources.get("s3_buckets", [])),
                "rds_databases": len(resources.get("rds_databases", [])),
                "vpcs": len(resources.get("vpcs", [])),
                "subnets": len(resources.get("subnets", [])),
                "security_groups": len(resources.get("security_groups", [])),
                "route_tables": len(resources.get("route_tables", [])),
                "internet_gateways": len(resources.get("internet_gateways", [])),
                "nat_gateways": len(resources.get("nat_gateways", [])),
                "iam_users": len(resources.get("iam_users", [])),
                "iam_roles": len(resources.get("iam_roles", [])),
                "lambda_functions": len(resources.get("lambda_functions", [])),
                "sns_topics": len(resources.get("sns_topics", [])),
                "sqs_queues": len(resources.get("sqs_queues", [])),
                "ecs_clusters": len(resources.get("ecs_clusters", []))
            },
            "saved_to_database": saved_counts,
            "summary": resources.get("summary", {})
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error triggering sync: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


async def _save_discovered_resources(
    session: AsyncSession,
    account_id: int,
    resources: dict,
    provider: CloudProvider
) -> dict:
    """
    Save discovered resources to database with upsert logic.

    Handles:
    - S3 buckets → s3_buckets table + discovered_resources table
    - EC2 instances → ec2_instances table + discovered_resources table
    - VPCs → vpcs table + discovered_resources table
    - RDS instances → rds_instances table + discovered_resources table

    Returns count of saved resources by type
    """
    from app.inventory.models import VPC, RDSInstance
    from sqlalchemy import select as sql_select
    from sqlalchemy.dialects.postgresql import insert

    saved_counts = {
        "s3_buckets": 0,
        "ec2_instances": 0,
        "vpcs": 0,
        "rds_databases": 0,
        "total_saved": 0
    }

    try:
        # ===== Save S3 Buckets =====
        s3_buckets = resources.get("s3_buckets", [])
        for bucket_data in s3_buckets:
            try:
                # Check if bucket already exists
                stmt = sql_select(S3Bucket).where(
                    S3Bucket.cloud_account_id == account_id,
                    S3Bucket.bucket_name == bucket_data["name"]
                )
                result = await session.execute(stmt)
                existing_bucket = result.scalar_one_or_none()

                # Parse creation_date if it's a string
                creation_date = bucket_data.get("creation_date", datetime.utcnow())
                if isinstance(creation_date, str):
                    from dateutil import parser
                    creation_date = parser.parse(creation_date)
                # Convert to timezone-naive UTC datetime
                if hasattr(creation_date, 'tzinfo') and creation_date.tzinfo is not None:
                    creation_date = creation_date.replace(tzinfo=None)

                if existing_bucket:
                    # Update existing bucket
                    existing_bucket.last_updated = datetime.utcnow()
                    existing_bucket.last_scanned = datetime.utcnow()
                    session.add(existing_bucket)
                    logger.debug(f"Updated existing S3 bucket: {bucket_data['name']}")
                else:
                    # Create new bucket
                    bucket = S3Bucket(
                        cloud_account_id=account_id,
                        bucket_name=bucket_data["name"],
                        region=bucket_data.get("region", "us-east-1"),
                        creation_date=creation_date,
                        versioning_enabled=False,
                        encryption_enabled=False,
                        block_public_acls=True,
                        block_public_policy=True,
                        ignore_public_acls=True,
                        restrict_public_buckets=True,
                        discovered_at=datetime.utcnow(),
                        last_updated=datetime.utcnow(),
                        last_scanned=datetime.utcnow()
                    )
                    session.add(bucket)
                    logger.debug(f"Created new S3 bucket: {bucket_data['name']}")

                # Also save to generic DiscoveredResource table
                stmt = sql_select(DiscoveredResource).where(
                    DiscoveredResource.cloud_account_id == account_id,
                    DiscoveredResource.provider_resource_id == bucket_data["name"]
                )
                result = await session.execute(stmt)
                existing_resource = result.scalar_one_or_none()

                if not existing_resource:
                    discovered_resource = DiscoveredResource(
                        cloud_account_id=account_id,
                        provider=provider,
                        resource_type=ResourceType.S3_BUCKET,
                        provider_resource_id=bucket_data["name"],
                        resource_name=bucket_data["name"],
                        region=bucket_data.get("region", "us-east-1"),
                        state="active",
                        resource_metadata={"creation_date": str(bucket_data.get("creation_date", ""))},
                        discovered_at=datetime.utcnow()
                    )
                    session.add(discovered_resource)

                saved_counts["s3_buckets"] += 1
            except Exception as e:
                logger.error(f"Failed to save S3 bucket {bucket_data.get('name')}: {str(e)}")

        # ===== Save EC2 Instances =====
        ec2_instances = resources.get("ec2_instances", [])
        for instance_data in ec2_instances:
            try:
                stmt = sql_select(EC2Instance).where(
                    EC2Instance.cloud_account_id == account_id,
                    EC2Instance.instance_id == instance_data["instance_id"]
                )
                result = await session.execute(stmt)
                existing_instance = result.scalar_one_or_none()

                if existing_instance:
                    # Update existing
                    existing_instance.state = ResourceState(instance_data.get("state", "unknown"))
                    existing_instance.last_updated = datetime.utcnow()
                    existing_instance.last_scanned = datetime.utcnow()
                    session.add(existing_instance)
                else:
                    # Create new
                    instance = EC2Instance(
                        cloud_account_id=account_id,
                        instance_id=instance_data["instance_id"],
                        instance_type=instance_data.get("instance_type", "unknown"),
                        state=ResourceState(instance_data.get("state", "unknown")),
                        region=instance_data.get("region", "us-east-1"),
                        availability_zone=instance_data.get("availability_zone", ""),
                        launch_time=instance_data.get("launch_time", datetime.utcnow()),
                        discovered_at=datetime.utcnow(),
                        last_updated=datetime.utcnow()
                    )
                    session.add(instance)

                # Also save to DiscoveredResource
                stmt = sql_select(DiscoveredResource).where(
                    DiscoveredResource.cloud_account_id == account_id,
                    DiscoveredResource.provider_resource_id == instance_data["instance_id"]
                )
                result = await session.execute(stmt)
                if not result.scalar_one_or_none():
                    discovered_resource = DiscoveredResource(
                        cloud_account_id=account_id,
                        provider=provider,
                        resource_type=ResourceType.COMPUTE_INSTANCE,
                        provider_resource_id=instance_data["instance_id"],
                        resource_name=instance_data.get("instance_name", instance_data["instance_id"]),
                        region=instance_data.get("region", "us-east-1"),
                        state=instance_data.get("state", "unknown"),
                        resource_metadata=instance_data,
                        discovered_at=datetime.utcnow()
                    )
                    session.add(discovered_resource)

                saved_counts["ec2_instances"] += 1
            except Exception as e:
                logger.error(f"Failed to save EC2 instance: {str(e)}")

        # ===== Save VPCs =====
        vpcs = resources.get("vpcs", [])
        for vpc_data in vpcs:
            try:
                stmt = sql_select(VPC).where(
                    VPC.cloud_account_id == account_id,
                    VPC.vpc_id == vpc_data["vpc_id"]
                )
                result = await session.execute(stmt)
                existing_vpc = result.scalar_one_or_none()

                # Map VPC state to ResourceState enum
                # AWS VPC states: available, pending
                vpc_state_str = vpc_data.get("state", "unknown").lower()
                if vpc_state_str == "available":
                    vpc_state = ResourceState.RUNNING  # Map available to RUNNING
                elif vpc_state_str == "pending":
                    vpc_state = ResourceState.PENDING
                else:
                    vpc_state = ResourceState.UNKNOWN

                if existing_vpc:
                    existing_vpc.state = vpc_state
                    existing_vpc.last_updated = datetime.utcnow()
                    existing_vpc.last_scanned = datetime.utcnow()
                    session.add(existing_vpc)
                else:
                    vpc = VPC(
                        cloud_account_id=account_id,
                        vpc_id=vpc_data["vpc_id"],
                        cidr_block=vpc_data.get("cidr_block", ""),
                        state=vpc_state,
                        region=vpc_data.get("region", "us-east-1"),
                        dns_hostnames_enabled=vpc_data.get("dns_hostnames_enabled", False),
                        dns_support_enabled=vpc_data.get("dns_support_enabled", False),
                        discovered_at=datetime.utcnow(),
                        last_updated=datetime.utcnow()
                    )
                    session.add(vpc)

                # Save to DiscoveredResource
                stmt = sql_select(DiscoveredResource).where(
                    DiscoveredResource.cloud_account_id == account_id,
                    DiscoveredResource.provider_resource_id == vpc_data["vpc_id"]
                )
                result = await session.execute(stmt)
                if not result.scalar_one_or_none():
                    discovered_resource = DiscoveredResource(
                        cloud_account_id=account_id,
                        provider=provider,
                        resource_type=ResourceType.VPC,
                        provider_resource_id=vpc_data["vpc_id"],
                        resource_name=vpc_data.get("vpc_name", vpc_data["vpc_id"]),
                        region=vpc_data.get("region", "us-east-1"),
                        state=vpc_data.get("state", "available"),
                        resource_metadata=vpc_data,
                        discovered_at=datetime.utcnow()
                    )
                    session.add(discovered_resource)

                saved_counts["vpcs"] += 1
            except Exception as e:
                logger.error(f"Failed to save VPC: {str(e)}")

        # ===== Save RDS Databases =====
        rds_databases = resources.get("rds_databases", [])
        for rds_data in rds_databases:
            try:
                stmt = sql_select(RDSInstance).where(
                    RDSInstance.cloud_account_id == account_id,
                    RDSInstance.db_instance_identifier == rds_data["db_instance_identifier"]
                )
                result = await session.execute(stmt)
                existing_rds = result.scalar_one_or_none()

                if existing_rds:
                    existing_rds.state = ResourceState(rds_data.get("state", "unknown"))
                    existing_rds.last_updated = datetime.utcnow()
                    existing_rds.last_scanned = datetime.utcnow()
                    session.add(existing_rds)
                else:
                    rds = RDSInstance(
                        cloud_account_id=account_id,
                        db_instance_identifier=rds_data["db_instance_identifier"],
                        engine=rds_data.get("engine", "unknown"),
                        engine_version=rds_data.get("engine_version", ""),
                        db_instance_class=rds_data.get("instance_class", "db.t3.micro"),
                        state=ResourceState(rds_data.get("state", "unknown")),
                        region=rds_data.get("region", "us-east-1"),
                        availability_zone=rds_data.get("availability_zone", ""),
                        allocated_storage=rds_data.get("allocated_storage", 20),
                        encryption_enabled=rds_data.get("encryption_enabled", False),
                        publicly_accessible=rds_data.get("publicly_accessible", False),
                        discovered_at=datetime.utcnow(),
                        last_updated=datetime.utcnow()
                    )
                    session.add(rds)

                # Save to DiscoveredResource
                stmt = sql_select(DiscoveredResource).where(
                    DiscoveredResource.cloud_account_id == account_id,
                    DiscoveredResource.provider_resource_id == rds_data["db_instance_identifier"]
                )
                result = await session.execute(stmt)
                if not result.scalar_one_or_none():
                    discovered_resource = DiscoveredResource(
                        cloud_account_id=account_id,
                        provider=provider,
                        resource_type=ResourceType.RDS_DATABASE,
                        provider_resource_id=rds_data["db_instance_identifier"],
                        resource_name=rds_data.get("db_name", rds_data["db_instance_identifier"]),
                        region=rds_data.get("region", "us-east-1"),
                        state=rds_data.get("state", "unknown"),
                        resource_metadata=rds_data,
                        discovered_at=datetime.utcnow()
                    )
                    session.add(discovered_resource)

                saved_counts["rds_databases"] += 1
            except Exception as e:
                logger.error(f"Failed to save RDS instance: {str(e)}")

        # Commit all changes
        await session.commit()

        # Calculate total
        saved_counts["total_saved"] = sum([
            saved_counts["s3_buckets"],
            saved_counts["ec2_instances"],
            saved_counts["vpcs"],
            saved_counts["rds_databases"]
        ])

        logger.info(f"Successfully saved resources to database: {saved_counts}")

    except Exception as e:
        logger.error(f"Error saving resources to database: {str(e)}", exc_info=True)
        await session.rollback()
        raise

    return saved_counts
