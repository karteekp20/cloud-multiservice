"""
Bulk Operations Service
High-performance bulk insert/update operations using PostgreSQL features
"""

from typing import List, Dict, Any
from sqlalchemy import select, insert, update, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from app.models import CloudResource
from app.core.logging import get_logger

logger = get_logger(__name__)


class BulkOperationsService:
    """Service for bulk database operations with high performance"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def bulk_upsert_resources(
        self,
        resources: List[Dict[str, Any]],
        account_id: int
    ) -> Dict[str, int]:
        """
        Bulk insert or update resources using PostgreSQL ON CONFLICT

        This is 100x faster than individual inserts for large datasets.

        Args:
            resources: List of resource dictionaries
            account_id: Account ID to associate resources with

        Returns:
            Dict with counts: {inserted: X, updated: Y, total: Z}
        """
        if not resources:
            return {"inserted": 0, "updated": 0, "total": 0}

        start_time = datetime.utcnow()

        # Prepare resource data
        resource_records = []
        for resource in resources:
            record = {
                "account_id": account_id,
                "cloud_provider": resource.get("cloud_provider"),
                "resource_type": resource.get("resource_type"),
                "resource_id": resource.get("resource_id"),
                "resource_name": resource.get("resource_name"),
                "resource_arn": resource.get("resource_arn"),
                "region": resource.get("region", "unknown"),
                "availability_zone": resource.get("availability_zone"),
                "state": resource.get("state", "unknown"),
                "resource_config": resource.get("resource_config", {}),
                "tags": resource.get("tags", {}),
                "last_synced_at": datetime.utcnow(),
                "discovered_at": resource.get("discovered_at", datetime.utcnow()),
                "estimated_monthly_cost": resource.get("estimated_monthly_cost"),
                "compliance_status": resource.get("compliance_status"),
                "is_deleted": False
            }
            resource_records.append(record)

        # Use PostgreSQL INSERT ... ON CONFLICT DO UPDATE
        stmt = pg_insert(CloudResource).values(resource_records)

        # On conflict (duplicate resource), update the record
        stmt = stmt.on_conflict_do_update(
            index_elements=['account_id', 'cloud_provider', 'resource_id'],
            set_={
                'resource_name': stmt.excluded.resource_name,
                'resource_arn': stmt.excluded.resource_arn,
                'region': stmt.excluded.region,
                'availability_zone': stmt.excluded.availability_zone,
                'state': stmt.excluded.state,
                'resource_config': stmt.excluded.resource_config,
                'tags': stmt.excluded.tags,
                'last_synced_at': stmt.excluded.last_synced_at,
                'estimated_monthly_cost': stmt.excluded.estimated_monthly_cost,
                'compliance_status': stmt.excluded.compliance_status,
                'is_deleted': False  # Un-delete if previously marked deleted
            }
        )

        # Execute bulk operation
        result = await self.session.execute(stmt)
        await self.session.commit()

        elapsed = (datetime.utcnow() - start_time).total_seconds()

        logger.info(
            f"Bulk upserted {len(resources)} resources in {elapsed:.2f}s "
            f"({len(resources)/elapsed:.0f} resources/sec)"
        )

        return {
            "inserted": result.rowcount,  # This will be total affected rows
            "updated": 0,  # PostgreSQL doesn't return separate counts
            "total": len(resources),
            "duration_seconds": elapsed
        }

    async def mark_missing_resources_deleted(
        self,
        account_id: int,
        cloud_provider: str,
        synced_resource_ids: List[str]
    ) -> int:
        """
        Mark resources as deleted if they weren't in the sync

        This is a soft delete to maintain history.

        Returns:
            Number of resources marked as deleted
        """
        # Find resources that exist in DB but weren't in sync
        stmt = (
            update(CloudResource)
            .where(CloudResource.account_id == account_id)
            .where(CloudResource.cloud_provider == cloud_provider)
            .where(CloudResource.is_deleted == False)
            .where(CloudResource.resource_id.notin_(synced_resource_ids))
            .values(
                is_deleted=True,
                deleted_at=datetime.utcnow()
            )
        )

        result = await self.session.execute(stmt)
        await self.session.commit()

        deleted_count = result.rowcount

        if deleted_count > 0:
            logger.info(
                f"Marked {deleted_count} resources as deleted for account {account_id}"
            )

        return deleted_count

    async def bulk_delete_resources(
        self,
        account_id: int,
        resource_ids: List[str]
    ) -> int:
        """
        Permanently delete resources (hard delete)

        Use with caution - prefer soft delete (mark_missing_resources_deleted)

        Returns:
            Number of resources deleted
        """
        stmt = (
            delete(CloudResource)
            .where(CloudResource.account_id == account_id)
            .where(CloudResource.resource_id.in_(resource_ids))
        )

        result = await self.session.execute(stmt)
        await self.session.commit()

        return result.rowcount

    async def get_resource_counts_by_type(
        self,
        account_id: int
    ) -> Dict[str, int]:
        """
        Get resource counts grouped by type

        Optimized query with GROUP BY

        Returns:
            Dict mapping resource_type to count
        """
        from sqlalchemy import func

        stmt = (
            select(
                CloudResource.resource_type,
                func.count(CloudResource.id).label('count')
            )
            .where(CloudResource.account_id == account_id)
            .where(CloudResource.is_deleted == False)
            .group_by(CloudResource.resource_type)
        )

        result = await self.session.execute(stmt)

        counts = {row.resource_type: row.count for row in result}
        return counts

    async def get_resource_counts_by_region(
        self,
        account_id: int
    ) -> Dict[str, int]:
        """
        Get resource counts grouped by region

        Returns:
            Dict mapping region to count
        """
        from sqlalchemy import func

        stmt = (
            select(
                CloudResource.region,
                func.count(CloudResource.id).label('count')
            )
            .where(CloudResource.account_id == account_id)
            .where(CloudResource.is_deleted == False)
            .group_by(CloudResource.region)
        )

        result = await self.session.execute(stmt)

        counts = {row.region: row.count for row in result}
        return counts

    async def cleanup_old_deleted_resources(
        self,
        days_old: int = 90
    ) -> int:
        """
        Permanently delete resources that have been soft-deleted for > days_old

        This cleans up old data to save space

        Returns:
            Number of resources permanently deleted
        """
        from datetime import timedelta

        cutoff_date = datetime.utcnow() - timedelta(days=days_old)

        stmt = (
            delete(CloudResource)
            .where(CloudResource.is_deleted == True)
            .where(CloudResource.deleted_at < cutoff_date)
        )

        result = await self.session.execute(stmt)
        await self.session.commit()

        deleted_count = result.rowcount

        if deleted_count > 0:
            logger.info(
                f"Permanently deleted {deleted_count} resources older than {days_old} days"
            )

        return deleted_count
